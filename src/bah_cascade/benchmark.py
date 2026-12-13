"""Configurable runtime benchmarking for resolved experimental designs."""

from __future__ import annotations

import os
import platform
import statistics
import time
from collections.abc import Iterator
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version

from bah_cascade.cascade import simulate_all_seeds
from bah_cascade.config import DesignConfig
from bah_cascade.growth import Network, grow_phase1, grow_phase2
from bah_cascade.metrics import network_metrics
from bah_cascade.rng import base_seed, intervention_seed, make_rng

DEFAULT_SAMPLE_SIZE = 60
_BENCHMARK_REPLICATE = 1

Cell = tuple[int, float, float, float, float]


@dataclass(frozen=True, slots=True)
class PhiTiming:
    """Cascade timings pooled over the sampled networks for one threshold."""

    phi: float
    cascades: int
    seconds: float

    @property
    def cascades_per_second(self) -> float:
        """Return the measured throughput, or ``NaN`` for a zero duration."""
        if self.seconds <= 0.0:
            return float("nan")
        return self.cascades / self.seconds


@dataclass(frozen=True, slots=True)
class NetworkTiming:
    """Wall-clock time for one sampled final network.

    ``seconds`` includes phase-2 growth, network metrics, and every cascade at
    the thresholds of the configuration. Phase-1 generation is reported
    separately because one base graph is shared by all phase-2 networks of a
    baseline.
    """

    m: int
    h1: float
    p1: float
    h2: float
    p2: float
    seconds: float
    cascades: int


@dataclass(frozen=True, slots=True)
class BenchmarkReport:
    """Measured sample and linear projection for the resolved design."""

    config_name: str
    master_seed: int
    sample_size: int
    networks: tuple[NetworkTiming, ...]
    phi: tuple[PhiTiming, ...]
    phase1_seconds: float
    phase1_samples: int
    phase2_seconds: float
    metrics_seconds: float
    cascade_seconds: float
    projected_networks: int
    projected_cascades: int
    projected_phase1_seconds: float
    environment: dict[str, str]

    @property
    def sampled_networks(self) -> int:
        """Return the number of final networks in the sample."""
        return len(self.networks)

    @property
    def sampled_cascades(self) -> int:
        """Return the number of cascades in the sample."""
        return sum(timing.cascades for timing in self.networks)

    @property
    def mean_network_seconds(self) -> float:
        """Return the mean per-network time for phase-2 work and cascades."""
        return statistics.fmean(timing.seconds for timing in self.networks)

    @property
    def projected_remaining_seconds(self) -> float:
        """Return the projected time for phase-2 work and cascades."""
        return self.mean_network_seconds * self.projected_networks

    @property
    def projected_seconds(self) -> float:
        """Return the projected single-process wall-clock time."""
        return self.projected_phase1_seconds + self.projected_remaining_seconds

    def projected_hours(self, workers: int = 1) -> float:
        """Return the projected wall-clock time under linear process scaling."""
        if workers < 1:
            raise ValueError("workers must be at least 1")
        return self.projected_seconds / workers / 3600.0


def _package_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def _environment() -> dict[str, str]:
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor() or "unknown",
        "logical_cpus": str(os.cpu_count() or 0),
        "numpy": _package_version("numpy"),
        "networkx": _package_version("networkx"),
        "scipy": _package_version("scipy"),
    }


def _iter_cells(config: DesignConfig) -> Iterator[Cell]:
    for m in config.network.m_values:
        for h1 in config.h_values:
            for p1 in config.p_values:
                targets = ((h1, p1), *config.interventions_for(h1, p1))
                for h2, p2 in targets:
                    yield (m, h1, p1, h2, p2)


def _select_cells(config: DesignConfig, sample_size: int) -> tuple[Cell, ...]:
    if sample_size < 1:
        raise ValueError("sample_size must be at least 1")
    cells = sorted(_iter_cells(config))
    if sample_size >= len(cells):
        return tuple(cells)
    if sample_size == 1:
        return (cells[len(cells) // 2],)
    step = (len(cells) - 1) / (sample_size - 1)
    indices = [round(index * step) for index in range(sample_size)]
    return tuple(cells[index] for index in indices)


def projected_counts(config: DesignConfig) -> tuple[int, int]:
    """Return the number of networks and cascades in the resolved design."""
    parameters = config.parameters()
    n_nodes = config.network.n1 + config.network.n2
    networks = (
        int(parameters["baselines"])
        * (int(parameters["interventions_per_baseline"]) + 1)
        * int(parameters["R"])
    )
    cascades = networks * n_nodes * len(config.cascade.phi_values)
    return networks, cascades


def benchmark(
    config: DesignConfig,
    master_seed: int,
    sample_size: int = DEFAULT_SAMPLE_SIZE,
) -> BenchmarkReport:
    """Measure a deterministic sample of ``config`` and project the full run.

    One final network is built per sampled ``(m, h1, p1, h2, p2)`` cell at
    replicate 1. The projection assumes that the sample represents the full
    design and that the per-network cost does not depend on the replicate.
    """
    if isinstance(master_seed, bool) or not isinstance(master_seed, int) or master_seed < 0:
        raise ValueError("master_seed must be a non-negative integer")

    cells = _select_cells(config, sample_size)
    phi_values = config.cascade.phi_values

    phase1_seconds = 0.0
    phase1_samples = 0
    phase2_seconds = 0.0
    metrics_seconds = 0.0
    cascade_seconds = 0.0
    phi_seconds = {phi: 0.0 for phi in phi_values}
    phi_cascades = {phi: 0 for phi in phi_values}
    network_timings: list[NetworkTiming] = []
    base_graphs: dict[tuple[int, float, float], Network] = {}

    for m, h1, p1, h2, p2 in cells:
        key = (m, h1, p1)
        base_graph = base_graphs.get(key)
        if base_graph is None:
            started = time.perf_counter()
            base_graph = grow_phase1(
                m,
                h1,
                p1,
                config.network.n1,
                make_rng(base_seed(master_seed, m, h1, p1, _BENCHMARK_REPLICATE)),
            )
            phase1_seconds += time.perf_counter() - started
            phase1_samples += 1
            base_graphs[key] = base_graph

        started = time.perf_counter()
        network = grow_phase2(
            base_graph,
            m,
            h2,
            p2,
            config.network.n2,
            make_rng(
                intervention_seed(
                    master_seed,
                    m,
                    h1,
                    p1,
                    _BENCHMARK_REPLICATE,
                    h2,
                    p2,
                )
            ),
        )
        phase2_elapsed = time.perf_counter() - started
        phase2_seconds += phase2_elapsed

        started = time.perf_counter()
        network_metrics(network)
        metrics_elapsed = time.perf_counter() - started
        metrics_seconds += metrics_elapsed

        network_cascades = 0
        network_seconds = 0.0
        for phi in phi_values:
            started = time.perf_counter()
            results = simulate_all_seeds(network, phi)
            elapsed = time.perf_counter() - started
            phi_seconds[phi] += elapsed
            phi_cascades[phi] += len(results)
            network_seconds += elapsed
            network_cascades += len(results)
            cascade_seconds += elapsed

        network_timings.append(
            NetworkTiming(
                m=m,
                h1=h1,
                p1=p1,
                h2=h2,
                p2=p2,
                seconds=phase2_elapsed + metrics_elapsed + network_seconds,
                cascades=network_cascades,
            )
        )

    projected_networks, projected_cascades = projected_counts(config)
    parameters = config.parameters()
    g0_count = int(parameters["baselines"]) * int(parameters["R"])
    projected_phase1_seconds = (phase1_seconds / phase1_samples) * g0_count
    phi_timings = tuple(
        PhiTiming(phi=phi, cascades=phi_cascades[phi], seconds=phi_seconds[phi])
        for phi in phi_values
    )

    return BenchmarkReport(
        config_name=config.name,
        master_seed=master_seed,
        sample_size=len(cells),
        networks=tuple(network_timings),
        phi=phi_timings,
        phase1_seconds=phase1_seconds,
        phase1_samples=phase1_samples,
        phase2_seconds=phase2_seconds,
        metrics_seconds=metrics_seconds,
        cascade_seconds=cascade_seconds,
        projected_networks=projected_networks,
        projected_cascades=projected_cascades,
        projected_phase1_seconds=projected_phase1_seconds,
        environment=_environment(),
    )
