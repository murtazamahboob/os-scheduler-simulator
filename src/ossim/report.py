"""Text and SVG rendering: Gantt charts and comparison tables."""

from __future__ import annotations

from .paging import PagingResult
from .processes import Process
from .scheduler import (
    IDLE,
    GanttSlice,
    average_metrics,
    compute_metrics,
    context_switches,
)


def gantt_text(gantt: list[GanttSlice]) -> str:
    """One-line text Gantt, e.g. ``| P1 0-5 | P2 5-8 |``."""
    parts = [f"{pid} {start}-{end}" for pid, start, end in gantt]
    return "| " + " | ".join(parts) + " |"


def schedule_report(
    name: str, gantt: list[GanttSlice], processes: list[Process]
) -> str:
    """Gantt + per-process table + averages for one scheduler run."""
    metrics = compute_metrics(gantt, processes)
    averages = average_metrics(metrics)
    lines = [
        f"{name}: {gantt_text(gantt)}",
        "  pid  arrival  burst  completion  turnaround  waiting  response",
    ]
    for proc in processes:
        m = metrics[proc.pid]
        lines.append(
            f"  {m.pid:<4} {m.arrival:>7}  {m.burst:>5}  {m.completion:>10}  "
            f"{m.turnaround:>10}  {m.waiting:>7}  {m.response:>8}"
        )
    lines.append(
        f"  avg waiting {averages['waiting']:.2f}, "
        f"avg turnaround {averages['turnaround']:.2f}, "
        f"avg response {averages['response']:.2f}, "
        f"context switches {context_switches(gantt)}"
    )
    return "\n".join(lines)


def gantt_svg(gantt: list[GanttSlice], title: str = "Gantt chart") -> str:
    """A small deterministic SVG Gantt chart (dark background)."""
    if not gantt:
        raise ValueError("gantt must not be empty")
    total = max(end for _, _, end in gantt)
    if total <= 0:
        raise ValueError("gantt must span a positive time")
    width, height = 720, 110
    left, right, top, bar_height = 10, 10, 34, 34
    usable = width - left - right
    palette = ["#4da3ff", "#ffb84d", "#7dff9a", "#ff7db1", "#c792ff", "#5eead4"]
    pid_order: list[str] = []
    for pid, _, _ in gantt:
        if pid != IDLE and pid not in pid_order:
            pid_order.append(pid)

    def colour(pid: str) -> str:
        if pid == IDLE:
            return "#2a2f3a"
        return palette[pid_order.index(pid) % len(palette)]

    rows = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#11151c"/>',
        f'<text x="{left}" y="20" fill="#e8ecf3" font-family="monospace" '
        f'font-size="13">{title}</text>',
    ]
    for pid, start, end in gantt:
        x = left + usable * start / total
        w = usable * (end - start) / total
        rows.append(
            f'<rect x="{x:.1f}" y="{top}" width="{w:.1f}" height="{bar_height}" '
            f'fill="{colour(pid)}" stroke="#11151c"/>'
        )
        if w >= 26:
            rows.append(
                f'<text x="{x + w / 2:.1f}" y="{top + 21}" fill="#11151c" '
                f'font-family="monospace" font-size="11" text-anchor="middle">'
                f"{pid}</text>"
            )
        rows.append(
            f'<text x="{x:.1f}" y="{top + bar_height + 16}" fill="#9aa4b5" '
            f'font-family="monospace" font-size="10">{start}</text>'
        )
    rows.append(
        f'<text x="{left + usable:.1f}" y="{top + bar_height + 16}" '
        f'fill="#9aa4b5" font-family="monospace" font-size="10">{total}</text>'
    )
    rows.append("</svg>")
    return "\n".join(rows) + "\n"


def paging_report(results: list[PagingResult]) -> str:
    """Fault-count table for a set of paging runs."""
    lines = ["  policy    frames  faults  hits  fault rate"]
    for result in results:
        lines.append(
            f"  {result.policy:<9} {result.frames:>6}  {result.faults:>6}  "
            f"{result.hits:>4}  {result.fault_rate:.3f}"
        )
    return "\n".join(lines)
