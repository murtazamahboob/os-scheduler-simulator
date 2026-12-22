"""Command-line interface: ``ossim demo|benchmark|schedule|paging|deadlock``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .deadlock import DEADLOCKED_GRAPH, SAFE_GRAPH, blocked_processes, find_cycle
from .paging import (
    BELADY_REFERENCE_STRING,
    CLASSIC_REFERENCE_STRING,
    POLICIES,
    belady_anomaly,
)
from .processes import CLASSIC_WORKLOAD, SRTF_WORKLOAD
from .report import gantt_svg, paging_report, schedule_report
from .scheduler import (
    fcfs,
    priority_schedule,
    round_robin,
    sjf,
    srtf,
)


def cmd_demo(_args: argparse.Namespace) -> int:
    print("=== OS Scheduler & Memory Simulator — demo ===\n")
    workload = list(CLASSIC_WORKLOAD)
    print("Classic workload: P1(0,5) P2(1,3) P3(2,8) P4(3,6) — (arrival, burst)\n")
    print(schedule_report("FCFS", fcfs(workload), workload))
    print()
    print(schedule_report("SJF", sjf(workload), workload))
    print()
    print(schedule_report("Round-Robin q=2", round_robin(workload, quantum=2), workload))
    print()
    srtf_workload = list(SRTF_WORKLOAD)
    print("SRTF workload: P1(0,8) P2(1,4) P3(2,9) P4(3,5)\n")
    print(schedule_report("SRTF", srtf(srtf_workload), srtf_workload))
    print()
    print("Paging: classic reference string, 3 frames")
    results = [policy(CLASSIC_REFERENCE_STRING, 3) for policy in POLICIES.values()]
    print(paging_report(results))
    print()
    anomaly = belady_anomaly()
    print(
        "Belady's anomaly (FIFO on "
        + ",".join(str(p) for p in BELADY_REFERENCE_STRING)
        + "): "
        + ", ".join(f"{frames} frames -> {faults} faults" for frames, faults in anomaly.items())
    )
    print()
    cycle = find_cycle(DEADLOCKED_GRAPH)
    print(f"Deadlock demo: cycle = {' -> '.join(cycle) if cycle else None}")
    print(f"Blocked processes: {', '.join(blocked_processes(DEADLOCKED_GRAPH))}")
    print(f"Safe graph cycle: {find_cycle(SAFE_GRAPH)}")
    return 0


def cmd_benchmark(_args: argparse.Namespace) -> int:
    workload = list(CLASSIC_WORKLOAD)
    runs = [
        ("FCFS", fcfs(workload)),
        ("SJF", sjf(workload)),
        ("SRTF", srtf(workload)),
        ("RR q=2", round_robin(workload, quantum=2)),
        ("RR q=4", round_robin(workload, quantum=4)),
        ("Priority", priority_schedule(workload)),
        ("Priority+aging(3)", priority_schedule(workload, aging_interval=3)),
    ]
    print("Scheduler benchmark on the classic workload (no single winner):\n")
    for name, gantt in runs:
        print(schedule_report(name, gantt, workload))
        print()
    print("Paging benchmark on the classic reference string:\n")
    for frames in (2, 3, 4, 5):
        results = [policy(CLASSIC_REFERENCE_STRING, frames) for policy in POLICIES.values()]
        print(f"frames={frames}")
        print(paging_report(results))
    return 0


def cmd_schedule(args: argparse.Namespace) -> int:
    workload = list(CLASSIC_WORKLOAD)
    if args.algo == "fcfs":
        gantt = fcfs(workload)
    elif args.algo == "sjf":
        gantt = sjf(workload)
    elif args.algo == "srtf":
        gantt = srtf(workload)
    elif args.algo == "rr":
        gantt = round_robin(workload, quantum=args.quantum)
    else:
        gantt = priority_schedule(workload, aging_interval=args.aging)
    print(schedule_report(args.algo, gantt, workload))
    if args.svg:
        out = Path(args.svg)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(gantt_svg(gantt, title=f"Gantt — {args.algo}"), encoding="utf-8")
        print(f"wrote {out}")
    return 0


def cmd_paging(args: argparse.Namespace) -> int:
    reference = (
        BELADY_REFERENCE_STRING if args.string == "belady" else CLASSIC_REFERENCE_STRING
    )
    result = POLICIES[args.policy](reference, args.frames)
    print(
        f"{result.policy} frames={result.frames}: faults={result.faults} "
        f"hits={result.hits} fault_rate={result.fault_rate:.3f}"
    )
    return 0


def cmd_deadlock(_args: argparse.Namespace) -> int:
    cycle = find_cycle(DEADLOCKED_GRAPH)
    print(f"cycle: {' -> '.join(cycle) if cycle else 'none'}")
    print(f"blocked: {', '.join(blocked_processes(DEADLOCKED_GRAPH))}")
    print(f"safe graph cycle: {find_cycle(SAFE_GRAPH)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ossim",
        description="OS scheduler & memory simulator (offline, deterministic).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run the bundled deterministic demo")
    sub.add_parser("benchmark", help="compare every scheduler and paging policy")
    schedule = sub.add_parser("schedule", help="run one scheduler on the classic workload")
    schedule.add_argument(
        "--algo", choices=["fcfs", "sjf", "srtf", "rr", "priority"], default="fcfs"
    )
    schedule.add_argument("--quantum", type=int, default=4)
    schedule.add_argument("--aging", type=int, default=None)
    schedule.add_argument("--svg", default=None, help="also write an SVG Gantt chart")
    paging = sub.add_parser("paging", help="run one paging policy")
    paging.add_argument("--policy", choices=sorted(POLICIES), default="fifo")
    paging.add_argument("--frames", type=int, default=3)
    paging.add_argument("--string", choices=["classic", "belady"], default="classic")
    sub.add_parser("deadlock", help="run the wait-for graph deadlock demo")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "demo": cmd_demo,
        "benchmark": cmd_benchmark,
        "schedule": cmd_schedule,
        "paging": cmd_paging,
        "deadlock": cmd_deadlock,
    }
    try:
        return handlers[args.command](args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
