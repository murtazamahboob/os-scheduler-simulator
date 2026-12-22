"""Fictional processes and bundled workloads.

Every workload in this project is invented for teaching: process ids,
arrival times, burst times and priorities are small integers chosen so
the schedules can be checked by hand. No real workload trace is used.
"""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Process:
    """One fictional process.

    ``priority`` follows the common textbook convention: a *lower*
    number means a *higher* priority. It defaults to 0 and is only
    consulted by the priority scheduler.
    """

    pid: str
    arrival: int
    burst: int
    priority: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.pid, str) or not self.pid:
            raise ValueError("pid must be a non-empty string")
        if not isinstance(self.arrival, int) or isinstance(self.arrival, bool):
            raise ValueError("arrival must be an int")
        if self.arrival < 0:
            raise ValueError("arrival must be >= 0")
        if not isinstance(self.burst, int) or isinstance(self.burst, bool):
            raise ValueError("burst must be an int")
        if self.burst <= 0:
            raise ValueError("burst must be > 0")
        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise ValueError("priority must be an int")


def validate_processes(processes: list[Process]) -> list[Process]:
    """Return a defensive copy after checking the workload is sane."""
    if not processes:
        raise ValueError("at least one process is required")
    seen: set[str] = set()
    for proc in processes:
        if not isinstance(proc, Process):
            raise ValueError("every workload entry must be a Process")
        if proc.pid in seen:
            raise ValueError(f"duplicate pid: {proc.pid}")
        seen.add(proc.pid)
    return list(processes)


# Textbook-style workload used by the demo and the hand-checked tests.
# P1 arrives first and runs long; the rest arrive while it runs.
CLASSIC_WORKLOAD: tuple[Process, ...] = (
    Process("P1", arrival=0, burst=5, priority=3),
    Process("P2", arrival=1, burst=3, priority=1),
    Process("P3", arrival=2, burst=8, priority=2),
    Process("P4", arrival=3, burst=6, priority=2),
)

# Classic SRTF example (Silberschatz-style): a short job arriving at
# t=1 preempts the long first job.
SRTF_WORKLOAD: tuple[Process, ...] = (
    Process("P1", arrival=0, burst=8, priority=2),
    Process("P2", arrival=1, burst=4, priority=1),
    Process("P3", arrival=2, burst=9, priority=3),
    Process("P4", arrival=3, burst=5, priority=2),
)

# Priority example: P2 has the highest priority (1) but arrives after
# P1 has already started, so a non-preemptive priority scheduler runs
# P1 first, then P2, then the two priority-2 jobs in arrival order.
PRIORITY_WORKLOAD: tuple[Process, ...] = (
    Process("P1", arrival=0, burst=4, priority=3),
    Process("P2", arrival=1, burst=3, priority=1),
    Process("P3", arrival=2, burst=2, priority=2),
    Process("P4", arrival=3, burst=5, priority=2),
)

# Aging example: P2 (priority 3) arrives early and waits behind the
# long P1; P3 (priority 1) arrives just before P1 finishes. Plain
# priority runs P3 first at t=10; with aging every 3 ticks, P2's
# effective priority has improved to 1 by then and the arrival
# tie-break runs P2 first.
AGING_WORKLOAD: tuple[Process, ...] = (
    Process("P1", arrival=0, burst=10, priority=2),
    Process("P2", arrival=1, burst=2, priority=3),
    Process("P3", arrival=9, burst=2, priority=1),
)

# A workload with an idle gap: the CPU has nothing to do from t=2 to
# t=10, so every scheduler must jump the clock instead of spinning.
IDLE_WORKLOAD: tuple[Process, ...] = (
    Process("P1", arrival=0, burst=2, priority=1),
    Process("P2", arrival=10, burst=3, priority=1),
)


def seeded_workload(seed: int = 42, count: int = 6) -> list[Process]:
    """Deterministic pseudo-random workload from an explicit seed.

    Uses a local ``random.Random`` instance, never global state, so
    two calls with the same seed always produce the same workload.
    """
    if count <= 0:
        raise ValueError("count must be > 0")
    rng = random.Random(seed)
    workload: list[Process] = []
    arrival = 0
    for index in range(1, count + 1):
        arrival += rng.randint(0, 3)
        workload.append(
            Process(
                pid=f"P{index}",
                arrival=arrival,
                burst=rng.randint(1, 9),
                priority=rng.randint(1, 4),
            )
        )
    return workload
