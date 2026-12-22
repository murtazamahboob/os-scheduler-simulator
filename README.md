# OS Scheduler & Memory Simulator — CPU Scheduling, Page Replacement & Deadlock Detection in Pure Python

An operating-system simulator built from scratch in pure stdlib Python: five CPU schedulers (FCFS, SJF, SRTF, round-robin, priority with aging) with Gantt charts and waiting/turnaround/response metrics, three page-replacement policies (FIFO, LRU, Optimal) including Belady's anomaly, and wait-for-graph deadlock detection. Fully offline and deterministic — no real processes, no real memory, no API key.

## Features

- **CPU schedulers from scratch** — FCFS, non-preemptive SJF, preemptive SRTF (tick-by-tick), round-robin with a configurable quantum, and non-preemptive priority scheduling with optional aging so a low-priority process cannot starve forever.
- **Gantt charts + honest metrics** — every run returns `(pid, start, end)` slices (idle time included), per-process completion/turnaround/waiting/response times, averages, and a context-switch count. Averages are compared, never crowned: the benchmark says "no single winner" because round-robin wins on response time and loses on waiting time.
- **Page replacement from scratch** — FIFO, LRU and Optimal (Belady) over bundled reference strings, with a full frame trace after every reference.
- **Belady's anomaly, demonstrated** — on the classic string `1,2,3,4,1,2,5,1,2,3,4,5`, FIFO faults 9 times with 3 frames but **10 times with 4 frames**: more memory, more faults. LRU and Optimal are stack algorithms and never get worse with more frames — the tests prove both directions.
- **Deadlock detection** — iterative DFS cycle detection over a wait-for graph, plus the full set of blocked processes (cycle members and everyone waiting behind them).
- **Deterministic by design** — tie-breaking is fixed everywhere (earlier arrival, then smaller pid), seeded workloads use a local `random.Random`, and nothing reads the wall clock, so two runs produce byte-identical output.
- **SVG Gantt chart** — `ossim schedule --svg out.svg` renders a dark-mode chart of any scheduler run.
- **Fictional data only** — invented processes (P1–P4), textbook reference strings, and invented wait-for graphs. Nothing touches a real OS.

## Example output

```text
=== OS Scheduler & Memory Simulator — demo ===

Classic workload: P1(0,5) P2(1,3) P3(2,8) P4(3,6) — (arrival, burst)

FCFS: | P1 0-5 | P2 5-8 | P3 8-16 | P4 16-22 |
  avg waiting 5.75, avg turnaround 11.25, avg response 5.75, context switches 3

SJF: | P1 0-5 | P2 5-8 | P4 8-14 | P3 14-22 |
  avg waiting 5.25, avg turnaround 10.75, avg response 5.25, context switches 3

Round-Robin q=2: | P1 0-2 | P2 2-4 | P3 4-6 | P1 6-8 | P4 8-10 | P2 10-11 | ... |
  avg waiting 9.75, avg turnaround 15.25, avg response 2.00, context switches 11

SRTF: | P1 0-1 | P2 1-5 | P4 5-10 | P1 10-17 | P3 17-26 |
  avg waiting 6.50, avg turnaround 13.00, avg response 4.25, context switches 4

Paging: classic reference string, 3 frames
  fifo           3      15     5  0.750
  lru            3      12     8  0.600
  optimal        3       9    11  0.450

Belady's anomaly (FIFO on 1,2,3,4,1,2,5,1,2,3,4,5): 3 frames -> 9 faults, 4 frames -> 10 faults

Deadlock demo: cycle = P1 -> P2 -> P3 -> P1
Blocked processes: P1, P2, P3, P4
Safe graph cycle: None
```

## Installation

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # runtime is stdlib-only; installs pytest for tests
.venv/bin/pip install -e .                  # optional: provides the `ossim` command
```

Requires Python 3.10+. No runtime dependencies.

## Usage

```bash
python examples/demo.py                       # schedulers, paging, deadlock
python examples/benchmark.py                  # every scheduler + policy, compared
ossim demo                                    # same demo via the installed CLI
ossim schedule --algo srtf                    # one scheduler on the classic workload
ossim schedule --algo rr --quantum 2 --svg outputs/gantt.svg
ossim paging --policy optimal --frames 3      # faults=9 on the classic string
ossim deadlock                                # cycle: P1 -> P2 -> P3 -> P1
python -m pytest -q                           # 53 tests
```

Library use:

```python
from ossim import CLASSIC_WORKLOAD, fcfs, compute_metrics, fifo

workload = list(CLASSIC_WORKLOAD)
gantt = fcfs(workload)                        # [('P1', 0, 5), ('P2', 5, 8), ...]
metrics = compute_metrics(gantt, workload)
print(metrics["P4"].waiting)                  # 13
print(fifo((1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5), 4).faults)  # 10 — Belady's anomaly
```

## How it works

1. **Processes** are frozen dataclasses (`pid`, `arrival`, `burst`, `priority` — lower number = higher priority), validated up front (positive burst, unique pids).
2. **Schedulers** each return a merged Gantt chart. SJF picks the shortest *arrived* job at each dispatch; SRTF re-evaluates every tick; round-robin enqueues arrivals that occur during a quantum *before* the preempted process re-joins (the textbook convention, documented in the code); priority aging improves a waiting process's effective priority by 1 per full aging interval, clamped at the best priority in the workload.
3. **Metrics** are derived from the Gantt chart alone and cross-checked against the bursts — a chart that under-serves a process raises instead of reporting wrong numbers.
4. **Paging** policies keep an explicit frame list and record a trace snapshot after every reference, so eviction choices are inspectable. Optimal evicts the page whose next use is furthest in the future (never-used-again pages go first).
5. **Deadlock detection** colours the wait-for graph white/grey/black with an iterative DFS in sorted order, so the reported cycle is deterministic; blocked processes are then closed over reverse waits.

## Honest limitations

This is a teaching simulator, not an operating system: one CPU, integer time ticks, no I/O bursts, no multiprocessor scheduling, no MLFQ, and burst times are known in advance (real schedulers must predict them). Optimal page replacement needs the future and exists only as the lower bound real policies are measured against. Deadlock detection reports a cycle in a static wait-for graph; it does not implement prevention, avoidance (Banker's algorithm) or recovery. It proves the scheduling, paging and deadlock mechanics correct and deterministic on small fictional workloads — it does not schedule real work.

## Project structure

```text
os-scheduler-simulator/
├── examples/
│   ├── benchmark.py      # every scheduler + paging policy, compared honestly
│   └── demo.py           # the deterministic demo
├── src/ossim/
│   ├── __init__.py       # public API
│   ├── __main__.py       # python -m ossim
│   ├── cli.py            # ossim demo|benchmark|schedule|paging|deadlock
│   ├── deadlock.py       # wait-for graph cycle detection
│   ├── paging.py         # FIFO / LRU / Optimal + Belady's anomaly
│   ├── processes.py      # Process + bundled fictional workloads
│   ├── report.py         # text Gantt, SVG Gantt, tables
│   └── scheduler.py      # FCFS / SJF / SRTF / RR / priority+aging, metrics
├── tests/                # 53 tests (scheduler, paging, deadlock, report/cli)
├── LICENSE
├── pyproject.toml
├── README.md
└── requirements.txt
```

## Tech stack

Python 3.10+ standard library only (`dataclasses`, `argparse`, `collections`, `random` with explicit seeds). Tests use pytest 9.2.0. Fully offline, deterministic, no model or API key.

## License

MIT — see `LICENSE`.
