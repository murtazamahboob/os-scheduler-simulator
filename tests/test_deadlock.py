"""Wait-for graph deadlock tests."""

import pytest

from ossim.deadlock import (
    DEADLOCKED_GRAPH,
    SAFE_GRAPH,
    blocked_processes,
    find_cycle,
    has_deadlock,
)


def test_deadlocked_graph_reports_the_cycle():
    assert find_cycle(DEADLOCKED_GRAPH) == ["P1", "P2", "P3", "P1"]
    assert has_deadlock(DEADLOCKED_GRAPH) is True


def test_safe_graph_has_no_cycle():
    assert find_cycle(SAFE_GRAPH) is None
    assert has_deadlock(SAFE_GRAPH) is False
    assert blocked_processes(SAFE_GRAPH) == []


def test_blocked_includes_processes_behind_the_cycle():
    # P4 waits for P1, which is in the cycle, so P4 can never proceed
    # either — even though P4 is not itself part of the cycle.
    assert blocked_processes(DEADLOCKED_GRAPH) == ["P1", "P2", "P3", "P4"]


def test_two_process_cycle():
    graph = {"P1": ("P2",), "P2": ("P1",)}
    assert find_cycle(graph) == ["P1", "P2", "P1"]


def test_self_loop_is_a_cycle():
    assert find_cycle({"P1": ("P1",)}) == ["P1", "P1"]
    assert has_deadlock({"P1": ("P1",)}) is True


def test_diamond_without_cycle_is_safe():
    graph = {"P1": ("P2", "P3"), "P2": ("P4",), "P3": ("P4",), "P4": ()}
    assert find_cycle(graph) is None


def test_cycle_found_through_a_longer_chain():
    graph = {
        "P1": ("P2",),
        "P2": ("P3",),
        "P3": ("P4",),
        "P4": ("P2",),  # P2 -> P3 -> P4 -> P2
    }
    assert find_cycle(graph) == ["P2", "P3", "P4", "P2"]


def test_invalid_graphs_are_rejected():
    with pytest.raises(ValueError):
        find_cycle({})
    with pytest.raises(ValueError):
        find_cycle({"P1": ("P9",)})  # unknown target
    with pytest.raises(ValueError):
        find_cycle({"": ()})


def test_deadlock_detection_is_deterministic():
    assert find_cycle(DEADLOCKED_GRAPH) == find_cycle(DEADLOCKED_GRAPH)
