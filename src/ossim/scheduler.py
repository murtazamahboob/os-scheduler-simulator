"""CPU schedulers from scratch.

Each scheduler takes a list of :class:`~ossim.processes.Process` and
returns a *Gantt chart*: a list of ``(pid, start, end)`` slices in
time order, with idle slices labelled ``"IDLE"``. Adjacent slices for
the same pid are merged, so a preemptive schedule still reads cleanly.

Tie-breaking is deterministic everywhere: earlier arrival first, then
the smaller pid (lexicographic). No scheduler reads the wall clock.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .processes import Process, validate_processes

IDLE = "IDLE"

GanttSlice = tuple[str, int, int]


def _merge(gantt: list[GanttSlice]) -> list[GanttSlice]:
    merged: list[GanttSlice] = []
    for pid, start, end in gantt:
        if end <= start:
            continue
        if merged and merged[-1][0] == pid and merged[-1][2] == start:
            merged[-1] = (pid, merged[-1][1], end)
        else:
            merged.append((pid, start, end))
    return merged


def _by_arrival(processes: list[Process]) -> list[Process]:
    return sorted(processes, key=lambda p: (p.arrival, p.pid))


def fcfs(processes: list[Process]) -> list[GanttSlice]:
    """First-come, first-served (non-preemptive)."""
    procs = _by_arrival(validate_processes(processes))
    gantt: list[GanttSlice] = []
    time = 0
    for proc in procs:
        if time < proc.arrival:
            gantt.append((IDLE, time, proc.arrival))
            time = proc.arrival
        gantt.append((proc.pid, time, time + proc.burst))
        time += proc.burst
    return _merge(gantt)


def sjf(processes: list[Process]) -> list[GanttSlice]:
    """Shortest-job-first (non-preemptive).

    At each dispatch, among the processes that have already arrived,
    run the one with the smallest burst. If none has arrived, idle
    until the next arrival.
    """
    remaining = _by_arrival(validate_processes(processes))
    gantt: list[GanttSlice] = []
    time = 0
    while remaining:
        ready = [p for p in remaining if p.arrival <= time]
        if not ready:
            nxt = min(p.arrival for p in remaining)
            gantt.append((IDLE, time, nxt))
            time = nxt
            continue
        chosen = min(ready, key=lambda p: (p.burst, p.arrival, p.pid))
        remaining.remove(chosen)
        gantt.append((chosen.pid, time, time + chosen.burst))
        time += chosen.burst
    return _merge(gantt)


def srtf(processes: list[Process]) -> list[GanttSlice]:
    """Shortest-remaining-time-first (preemptive SJF).

    Simulated one tick at a time: at every tick, run the arrived
    process with the least remaining burst. Ties keep the earlier
    arrival, then the smaller pid, so a running job is only preempted
    by a strictly shorter remaining time or a winning tie-break.
    """
    procs = validate_processes(processes)
    remaining = {p.pid: p.burst for p in procs}
    by_pid = {p.pid: p for p in procs}
    gantt: list[GanttSlice] = []
    time = 0
    unfinished = len(procs)
    while unfinished:
        ready = [
            by_pid[pid]
            for pid, left in remaining.items()
            if left > 0 and by_pid[pid].arrival <= time
        ]
        if not ready:
            nxt = min(
                by_pid[pid].arrival
                for pid, left in remaining.items()
                if left > 0
            )
            gantt.append((IDLE, time, nxt))
            time = nxt
            continue
        chosen = min(
            ready,
            key=lambda p: (remaining[p.pid], p.arrival, p.pid),
        )
        gantt.append((chosen.pid, time, time + 1))
        remaining[chosen.pid] -= 1
        if remaining[chosen.pid] == 0:
            unfinished -= 1
        time += 1
    return _merge(gantt)


def round_robin(processes: list[Process], quantum: int = 4) -> list[GanttSlice]:
    """Round-robin with a fixed time quantum.

    Processes join the ready queue in arrival order. A process that
    uses its whole quantum without finishing goes to the back of the
    queue; processes that arrive during a quantum join the queue
    *before* the preempted process re-joins it (the usual textbook
    convention, stated here so the Gantt charts are reproducible).
    """
    if not isinstance(quantum, int) or isinstance(quantum, bool) or quantum <= 0:
        raise ValueError("quantum must be a positive int")
    procs = _by_arrival(validate_processes(processes))
    remaining = {p.pid: p.burst for p in procs}
    by_pid = {p.pid: p for p in procs}
    queue: deque[str] = deque()
    gantt: list[GanttSlice] = []
    time = 0
    next_index = 0

    def enqueue_arrivals(up_to: int) -> None:
        nonlocal next_index
        while next_index < len(procs) and procs[next_index].arrival <= up_to:
            queue.append(procs[next_index].pid)
            next_index += 1

    enqueue_arrivals(time)
    while queue or next_index < len(procs):
        if not queue:
            nxt = procs[next_index].arrival
            gantt.append((IDLE, time, nxt))
            time = nxt
            enqueue_arrivals(time)
            continue
        pid = queue.popleft()
        run = min(quantum, remaining[pid])
        gantt.append((pid, time, time + run))
        time += run
        remaining[pid] -= run
        enqueue_arrivals(time)
        if remaining[pid] > 0:
            queue.append(pid)
    _ = by_pid  # kept for clarity; queue order carries the state
    return _merge(gantt)


def priority_schedule(
    processes: list[Process], aging_interval: int | None = None
) -> list[GanttSlice]:
    """Non-preemptive priority scheduling, optionally with aging.

    Lower priority number = higher priority. Without aging, a
    low-priority process can starve behind later high-priority
    arrivals. With ``aging_interval`` set, a waiting process's
    effective priority improves by 1 for every full
    ``aging_interval`` ticks it has waited since arrival (never below
    the best priority present in the workload), which bounds the wait.
    """
    if aging_interval is not None:
        if (
            not isinstance(aging_interval, int)
            or isinstance(aging_interval, bool)
            or aging_interval <= 0
        ):
            raise ValueError("aging_interval must be a positive int or None")
    remaining = _by_arrival(validate_processes(processes))
    best_priority = min(p.priority for p in remaining)
    gantt: list[GanttSlice] = []
    time = 0

    def effective(proc: Process) -> int:
        if aging_interval is None:
            return proc.priority
        waited = max(0, time - proc.arrival)
        return max(best_priority, proc.priority - waited // aging_interval)

    while remaining:
        ready = [p for p in remaining if p.arrival <= time]
        if not ready:
            nxt = min(p.arrival for p in remaining)
            gantt.append((IDLE, time, nxt))
            time = nxt
            continue
        chosen = min(ready, key=lambda p: (effective(p), p.arrival, p.pid))
        remaining.remove(chosen)
        gantt.append((chosen.pid, time, time + chosen.burst))
        time += chosen.burst
    return _merge(gantt)


@dataclass(frozen=True)
class ProcessMetrics:
    pid: str
    arrival: int
    burst: int
    first_start: int
    completion: int

    @property
    def turnaround(self) -> int:
        return self.completion - self.arrival

    @property
    def waiting(self) -> int:
        return self.turnaround - self.burst

    @property
    def response(self) -> int:
        return self.first_start - self.arrival


def compute_metrics(
    gantt: list[GanttSlice], processes: list[Process]
) -> dict[str, ProcessMetrics]:
    """Per-process completion / turnaround / waiting / response times."""
    procs = validate_processes(processes)
    by_pid = {p.pid: p for p in procs}
    first_start: dict[str, int] = {}
    completion: dict[str, int] = {}
    served: dict[str, int] = {p.pid: 0 for p in procs}
    for pid, start, end in gantt:
        if pid == IDLE:
            continue
        if pid not in by_pid:
            raise ValueError(f"gantt mentions unknown pid: {pid}")
        first_start.setdefault(pid, start)
        completion[pid] = end
        served[pid] += end - start
    metrics: dict[str, ProcessMetrics] = {}
    for proc in procs:
        if served[proc.pid] != proc.burst:
            raise ValueError(
                f"gantt serves {proc.pid} for {served[proc.pid]} ticks, "
                f"burst is {proc.burst}"
            )
        metrics[proc.pid] = ProcessMetrics(
            pid=proc.pid,
            arrival=proc.arrival,
            burst=proc.burst,
            first_start=first_start[proc.pid],
            completion=completion[proc.pid],
        )
    return metrics


def average_metrics(
    metrics: dict[str, ProcessMetrics],
) -> dict[str, float]:
    """Mean waiting / turnaround / response over all processes."""
    if not metrics:
        raise ValueError("metrics must not be empty")
    values = list(metrics.values())
    count = len(values)
    return {
        "waiting": sum(m.waiting for m in values) / count,
        "turnaround": sum(m.turnaround for m in values) / count,
        "response": sum(m.response for m in values) / count,
    }


def context_switches(gantt: list[GanttSlice]) -> int:
    """Number of times the CPU switches from one pid to another.

    Idle slices do not count as a process, so P1 -> IDLE -> P2 is one
    switch (P1 to P2), and P1 -> IDLE -> P1 is none.
    """
    pids = [pid for pid, _, _ in gantt if pid != IDLE]
    return sum(1 for a, b in zip(pids, pids[1:]) if a != b)


SCHEDULERS = {
    "fcfs": fcfs,
    "sjf": sjf,
    "srtf": srtf,
    "rr": round_robin,
    "priority": priority_schedule,
}
