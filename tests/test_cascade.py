"""Tests for synchronous threshold cascades."""

import pytest

from bah_cascade.cascade import run_cascade, simulate_all_seeds
from bah_cascade.growth import GROUP_A, GROUP_B, Network, _to_network, grow_phase1
from bah_cascade.rng import base_seed, make_rng


def _network_from_edges(
    n_nodes: int,
    edges: list[tuple[int, int]],
    groups: list[int],
) -> Network:
    adjacency: list[list[int]] = [[] for _ in range(n_nodes)]
    for left, right in edges:
        adjacency[left].append(right)
        adjacency[right].append(left)
    return _to_network(adjacency, groups)


def test_path_cascade_reaches_all_nodes_when_phi_is_half() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (1, 2), (2, 3)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    result = run_cascade(network, 0, 0.5)

    assert result.S_N == 4
    assert result.S_A == 2
    assert result.S_B == 2
    assert result.t_s == 3
    assert result.is_global


def test_star_leaf_seed_stays_isolated_when_phi_is_half() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (0, 2), (0, 3)],
        [GROUP_A, GROUP_B, GROUP_B, GROUP_B],
    )

    result = run_cascade(network, 1, 0.5)

    assert result.S_N == 1
    assert result.t_s == 0
    assert not result.is_global


def test_star_center_seed_activates_every_leaf_when_phi_is_half() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (0, 2), (0, 3)],
        [GROUP_A, GROUP_B, GROUP_B, GROUP_B],
    )

    result = run_cascade(network, 0, 0.5)

    assert result.S_N == 4
    assert result.t_s == 1
    assert result.is_global


def test_isolated_seed_stays_inactive_when_degree_is_zero() -> None:
    network = _network_from_edges(2, [], [GROUP_A, GROUP_B])

    result = run_cascade(network, 0, 0.0)

    assert result.S_N == 1
    assert result.t_s == 0
    assert not result.is_global


def test_cascade_activates_every_positive_degree_node_when_phi_is_zero() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (1, 2), (2, 3)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    result = run_cascade(network, 0, 0.0)

    assert result.S_N == 4
    assert result.t_s == 1


def test_cascade_is_not_global_when_half_the_network_is_active() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (2, 3)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    result = run_cascade(network, 0, 0.5)

    assert result.S_N == 2
    assert not result.is_global


def test_cascade_is_global_when_three_of_four_nodes_are_active() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (1, 2), (2, 0)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    result = run_cascade(network, 0, 0.5)

    assert result.S_N == 3
    assert result.is_global


def test_simulate_all_seeds_returns_one_result_per_node_when_exhaustive() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (1, 2), (2, 3)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    results = simulate_all_seeds(network, 0.5)

    assert [result.seed_id for result in results] == [0, 1, 2, 3]


def test_cascade_stays_inactive_when_active_neighbors_are_below_ceiling() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (0, 2), (0, 3)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    result = run_cascade(network, 1, 0.5)

    assert result.S_N == 1
    assert result.t_s == 0


def test_cascade_activates_when_active_neighbors_reach_ceiling() -> None:
    network = _network_from_edges(
        5,
        [(0, 1), (0, 2), (0, 3), (4, 1), (4, 2)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B, GROUP_A],
    )

    result = run_cascade(network, 4, 0.5)

    assert result.S_N == 5
    assert result.t_s == 3


@pytest.mark.parametrize("phi", [0.0, 1.0])
def test_simulate_all_seeds_matches_single_seed_runs_when_threshold_is_boundary(
    phi: float,
) -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (1, 2), (2, 3)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    results = simulate_all_seeds(network, phi)
    expected = [run_cascade(network, seed_id, phi) for seed_id in range(network.n_nodes)]

    assert results == tuple(expected)


def test_simulate_all_seeds_matches_single_seed_runs_when_network_is_disconnected() -> None:
    network = _network_from_edges(
        4,
        [(0, 1), (2, 3)],
        [GROUP_A, GROUP_B, GROUP_A, GROUP_B],
    )

    results = simulate_all_seeds(network, 0.5)
    expected = [run_cascade(network, seed_id, 0.5) for seed_id in range(network.n_nodes)]

    assert results == tuple(expected)


@pytest.mark.parametrize("phi", [0.10, 0.25])
def test_simulate_all_seeds_matches_single_seed_runs_when_network_is_grown(phi: float) -> None:
    network = grow_phase1(
        2,
        0.5,
        0.25,
        20,
        make_rng(base_seed(20261106, 2, 0.5, 0.25, 1)),
    )

    results = simulate_all_seeds(network, phi)
    expected = [run_cascade(network, seed_id, phi) for seed_id in range(network.n_nodes)]

    assert results == tuple(expected)
