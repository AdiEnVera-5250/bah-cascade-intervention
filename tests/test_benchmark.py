"""Tests for the configurable runtime benchmark."""

import pytest

from bah_cascade.benchmark import BenchmarkReport, _select_cells, benchmark, projected_counts
from bah_cascade.config import PILOT, SMOKE


def _cells(report: BenchmarkReport) -> list[tuple[int, float, float, float, float]]:
    return [(timing.m, timing.h1, timing.p1, timing.h2, timing.p2) for timing in report.networks]


def test_projected_counts_match_contract_when_pilot_is_measured() -> None:
    networks, cascades = projected_counts(PILOT)

    assert networks == 187_500
    assert cascades == 375_000_000


def test_benchmark_samples_every_cell_when_sample_exceeds_design() -> None:
    report = benchmark(SMOKE, master_seed=7, sample_size=10)

    assert report.sampled_networks == 2
    assert report.sampled_cascades == 60
    assert report.phase1_samples == 1
    assert report.projected_networks == 2
    assert report.projected_cascades == 60


def test_benchmark_selects_same_cells_when_repeated() -> None:
    first = benchmark(SMOKE, master_seed=7, sample_size=2)
    second = benchmark(SMOKE, master_seed=7, sample_size=2)

    assert _cells(first) == _cells(second)


def test_benchmark_limits_sample_when_size_is_smaller_than_design() -> None:
    report = benchmark(SMOKE, master_seed=7, sample_size=1)

    assert report.sampled_networks == 1
    assert report.sampled_cascades == 30


def test_benchmark_rejects_zero_sample_when_requested() -> None:
    with pytest.raises(ValueError):
        benchmark(SMOKE, master_seed=7, sample_size=0)


def test_selection_keeps_extremes_when_sample_is_smaller_than_design() -> None:
    full = _select_cells(PILOT, 1_000_000)
    sample = _select_cells(PILOT, 5)

    assert len(sample) == 5
    assert sample[0] == full[0]
    assert sample[-1] == full[-1]
