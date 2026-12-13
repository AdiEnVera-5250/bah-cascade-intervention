"""Synchronous threshold cascades with exhaustive single-node seeds."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix

from bah_cascade.growth import GROUP_A, GROUP_B, Network


@dataclass(frozen=True, slots=True)
class CascadeResult:
    """Steady-state summary of one cascade."""

    seed_id: int
    phi: float
    S_N: int
    S_A: int
    S_B: int
    t_s: int
    is_global: bool


def _validate_phi(phi: float) -> None:
    if not 0.0 <= phi <= 1.0:
        raise ValueError(f"phi must lie in [0, 1], got {phi!r}")


def _simulate(
    network: Network,
    seed_id: int,
    phi: float,
    degrees: np.ndarray,
    thresholds: np.ndarray,
) -> CascadeResult:
    n_nodes = network.n_nodes
    active = np.zeros(n_nodes, dtype=bool)
    active_neighbors = np.zeros(n_nodes, dtype=np.int32)
    active[seed_id] = True
    frontier = np.asarray([seed_id], dtype=np.int32)
    t_s = 0

    while frontier.size:
        starts = network.indptr[frontier]
        ends = network.indptr[frontier + 1]
        for start, end in zip(starts, ends, strict=True):
            np.add.at(active_neighbors, network.indices[start:end], 1)

        candidates = np.flatnonzero((~active) & (degrees > 0) & (active_neighbors >= thresholds))
        if candidates.size == 0:
            break
        active[candidates] = True
        frontier = candidates
        t_s += 1

    active_counts = np.bincount(network.groups[active], minlength=2)
    s_a = int(active_counts[GROUP_A])
    s_b = int(active_counts[GROUP_B])
    s_n = s_a + s_b
    return CascadeResult(
        seed_id=seed_id,
        phi=phi,
        S_N=s_n,
        S_A=s_a,
        S_B=s_b,
        t_s=t_s,
        is_global=2 * s_n > n_nodes,
    )


def _adjacency(network: Network) -> csr_matrix:
    """Return the symmetric adjacency matrix of ``network`` as sparse float."""
    n_nodes = network.n_nodes
    values = np.ones(network.indices.size, dtype=np.float32)
    return csr_matrix(
        (
            values,
            network.indices.astype(np.int64),
            network.indptr.astype(np.int64),
        ),
        shape=(n_nodes, n_nodes),
    )


def _simulate_all_seeds_batched(
    network: Network,
    phi: float,
    degrees: np.ndarray,
    thresholds: np.ndarray,
) -> tuple[CascadeResult, ...]:
    """Run every seed at once as one row of a seed-by-node boolean matrix.

    Each row evolves independently under the same synchronous rule, so the
    batched result is identical to ``_simulate`` for every seed. The sharing
    removes the per-cascade Python overhead: one sparse product per step
    produces the active-neighbor count of every node under every seed.
    """
    n_nodes = network.n_nodes
    adjacency = _adjacency(network)
    active = np.eye(n_nodes, dtype=bool)
    active_as_float = np.empty((n_nodes, n_nodes), dtype=np.float32)
    last_step = np.zeros(n_nodes, dtype=np.int32)
    step = 0

    while True:
        step += 1
        np.copyto(active_as_float, active)
        counts = (adjacency @ active_as_float.T).T
        newly_active = (~active) & (degrees > 0) & (counts >= thresholds)
        changed = newly_active.any(axis=1)
        if not changed.any():
            break
        active |= newly_active
        last_step[changed] = step

    s_n = active.sum(axis=1)
    s_a = active[:, network.groups == GROUP_A].sum(axis=1)
    group_a = np.asarray(s_a, dtype=np.int64)
    group_b = np.asarray(s_n, dtype=np.int64) - group_a
    return tuple(
        CascadeResult(
            seed_id=seed_id,
            phi=phi,
            S_N=int(s_n[seed_id]),
            S_A=int(group_a[seed_id]),
            S_B=int(group_b[seed_id]),
            t_s=int(last_step[seed_id]),
            is_global=2 * int(s_n[seed_id]) > n_nodes,
        )
        for seed_id in range(n_nodes)
    )


def run_cascade(network: Network, seed_id: int, phi: float) -> CascadeResult:
    """Run one synchronous cascade from ``seed_id`` at threshold ``phi``."""
    _validate_phi(phi)
    if not 0 <= seed_id < network.n_nodes:
        raise IndexError("seed_id is outside the network")
    degrees = network.degrees()
    thresholds = np.ceil(phi * degrees).astype(np.int32)
    return _simulate(network, seed_id, phi, degrees, thresholds)


def simulate_all_seeds(network: Network, phi: float) -> tuple[CascadeResult, ...]:
    """Run one cascade per node, in ascending seed order."""
    _validate_phi(phi)
    degrees = network.degrees()
    thresholds = np.ceil(phi * degrees).astype(np.int32)
    return _simulate_all_seeds_batched(network, phi, degrees, thresholds)
