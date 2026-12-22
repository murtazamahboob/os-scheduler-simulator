"""Hand-checked scheduler tests.

Every expected Gantt chart and average below was computed by hand
from the workload definitions, not copied from the implementation.
"""

import pytest

from ossim.processes import (
    AGING_WORKLOAD,
    CLASSIC_WORKLOAD,
    IDLE_WORKLOAD,
    PRIORITY_WORKLOAD,
    SRTF_WORKLOAD,
    Process,
    seeded_workload,
)
from ossim.scheduler import (
    average_metrics,
    compute_metrics,
    context_switches,
    fcfs,
    priority_schedule,
    round_robin,
    sjf,
    srtf,
)

CLASSIC = list(CLASSIC_WORKLOAD)


def test_fcfs_classic_gantt_and_averages():
    gantt = fcfs(CLASSIC)
    assert gantt == [("P1", 0, 5), ("P2", 5, 8), ("P3", 8, 16), ("P4", 16, 22)]
    averages = average_metrics(compute_metrics(gantt, CLASSIC))
    # waiting: 0, 4, 6, 13 -> 5.75 ; turnaround: 5, 7, 14, 19 -> 11.25
    assert averages["waiting"] == pytest.approx(5.75)
    assert averages["turnaround"] == pytest.approx(11.25)
    assert averages["response"] == pytest.approx(5.75)


def test_sjf_classic_runs_shortest_ready_first():
    gantt = sjf(CLASSIC)
    # P1 must run first (only arrival at t=0); then P2(3), P4(6), P3(8).
    assert gantt == [("P1", 0, 5), ("P2", 5, 8), ("P4", 8, 14), ("P3", 14, 22)]
    averages = average_metrics(compute_metrics(gantt, CLASSIC))
    assert averages["waiting"] == pytest.approx(5.25)


def test_srtf_textbook_workload_average_waiting():
    workload = list(SRTF_WORKLOAD)
    gantt = srtf(workload)
    assert gantt == [
        ("P1", 0, 1),
        ("P2", 1, 5),
        ("P4", 5, 10),
        ("P1", 10, 17),
        ("P3", 17, 26),
    ]
    averages = average_metrics(compute_metrics(gantt, workload))
    # waiting: P1 9, P2 0, P3 15, P4 2 -> 6.5 (the textbook answer)
    assert averages["waiting"] == pytest.approx(6.5)
    assert averages["turnaround"] == pytest.approx(13.0)


def test_srtf_never_worse_than_sjf_on_classic():
    sjf_wait = average_metrics(compute_metrics(sjf(CLASSIC), CLASSIC))["waiting"]
    srtf_wait = average_metrics(compute_metrics(srtf(CLASSIC), CLASSIC))["waiting"]
    assert srtf_wait == pytest.approx(5.0)
    assert srtf_wait <= sjf_wait


def test_round_robin_quantum_two_classic():
    gantt = round_robin(CLASSIC, quantum=2)
    assert gantt == [
        ("P1", 0, 2),
        ("P2", 2, 4),
        ("P3", 4, 6),
        ("P1", 6, 8),
        ("P4", 8, 10),
        ("P2", 10, 11),
        ("P3", 11, 13),
        ("P1", 13, 14),
        ("P4", 14, 16),
        ("P3", 16, 18),
        ("P4", 18, 20),
        ("P3", 20, 22),
    ]
    averages = average_metrics(compute_metrics(gantt, CLASSIC))
    # Round-robin trades waiting time for response time.
    assert averages["response"] == pytest.approx(2.0)
    assert averages["waiting"] == pytest.approx(9.75)
    assert context_switches(gantt) == 11


def test_round_robin_large_quantum_equals_fcfs():
    assert round_robin(CLASSIC, quantum=100) == fcfs(CLASSIC)


def test_round_robin_rejects_bad_quantum():
    with pytest.raises(ValueError):
        round_robin(CLASSIC, quantum=0)
    with pytest.raises(ValueError):
        round_robin(CLASSIC, quantum=-1)


def test_priority_workload_order():
    workload = list(PRIORITY_WORKLOAD)
    gantt = priority_schedule(workload)
    # P1 runs first (only arrival at t=0, non-preemptive), then the
    # priority-1 P2, then P3/P4 (both priority 2) in arrival order.
    assert gantt == [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 9), ("P4", 9, 14)]


def test_priority_without_aging_starves_low_priority():
    workload = list(AGING_WORKLOAD)
    gantt = priority_schedule(workload)
    assert gantt == [("P1", 0, 10), ("P3", 10, 12), ("P2", 12, 14)]


def test_priority_with_aging_rescues_the_waiting_process():
    workload = list(AGING_WORKLOAD)
    gantt = priority_schedule(workload, aging_interval=3)
    # At t=10, P2 has waited 9 ticks: effective priority 3 - 9//3 = 0,
    # clamped to the best priority (1), ties with P3, wins on arrival.
    assert gantt == [("P1", 0, 10), ("P2", 10, 12), ("P3", 12, 14)]


def test_priority_rejects_bad_aging_interval():
    with pytest.raises(ValueError):
        priority_schedule(CLASSIC, aging_interval=0)


def test_idle_gap_is_an_idle_slice_for_every_scheduler():
    workload = list(IDLE_WORKLOAD)
    expected = [("P1", 0, 2), ("IDLE", 2, 10), ("P2", 10, 13)]
    assert fcfs(workload) == expected
    assert sjf(workload) == expected
    assert srtf(workload) == expected
    assert round_robin(workload, quantum=2) == expected
    assert priority_schedule(workload) == expected


def test_single_process():
    workload = [Process("P1", arrival=3, burst=4)]
    assert fcfs(workload) == [("IDLE", 0, 3), ("P1", 3, 7)]
    metrics = compute_metrics(fcfs(workload), workload)
    assert metrics["P1"].waiting == 0
    assert metrics["P1"].response == 0


def test_metrics_reject_a_gantt_that_underserves_a_process():
    with pytest.raises(ValueError):
        compute_metrics([("P1", 0, 2)], CLASSIC)


def test_metrics_reject_unknown_pid():
    with pytest.raises(ValueError):
        compute_metrics([("PX", 0, 1)], CLASSIC)


def test_context_switches_ignores_idle():
    gantt = [("P1", 0, 2), ("IDLE", 2, 5), ("P1", 5, 6), ("P2", 6, 7)]
    assert context_switches(gantt) == 1


def test_invalid_workloads_are_rejected():
    with pytest.raises(ValueError):
        fcfs([])
    with pytest.raises(ValueError):
        fcfs([Process("P1", 0, 1), Process("P1", 1, 1)])
    with pytest.raises(ValueError):
        Process("P1", arrival=-1, burst=1)
    with pytest.raises(ValueError):
        Process("P1", arrival=0, burst=0)
    with pytest.raises(ValueError):
        Process("", arrival=0, burst=1)


def test_seeded_workload_is_deterministic():
    assert seeded_workload(seed=7, count=5) == seeded_workload(seed=7, count=5)
    assert seeded_workload(seed=7, count=5) != seeded_workload(seed=8, count=5)
    with pytest.raises(ValueError):
        seeded_workload(count=0)


def test_every_scheduler_serves_every_burst_exactly():
    workload = seeded_workload(seed=123, count=8)
    total_burst = sum(p.burst for p in workload)
    for gantt in (
        fcfs(workload),
        sjf(workload),
        srtf(workload),
        round_robin(workload, quantum=3),
        priority_schedule(workload, aging_interval=2),
    ):
        served = sum(end - start for pid, start, end in gantt if pid != "IDLE")
        assert served == total_burst
        # compute_metrics raises unless every burst is served exactly.
        compute_metrics(gantt, workload)


def test_schedulers_are_deterministic():
    workload = seeded_workload(seed=99, count=6)
    assert srtf(workload) == srtf(workload)
    assert round_robin(workload, quantum=2) == round_robin(workload, quantum=2)
