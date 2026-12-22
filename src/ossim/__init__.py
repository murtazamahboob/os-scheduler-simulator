"""OS Scheduler & Memory Simulator — public API."""

from .deadlock import blocked_processes, find_cycle, has_deadlock
from .paging import (
    BELADY_REFERENCE_STRING,
    CLASSIC_REFERENCE_STRING,
    PagingResult,
    belady_anomaly,
    fifo,
    lru,
    optimal,
)
from .processes import (
    AGING_WORKLOAD,
    CLASSIC_WORKLOAD,
    IDLE_WORKLOAD,
    PRIORITY_WORKLOAD,
    SRTF_WORKLOAD,
    Process,
    seeded_workload,
)
from .report import gantt_svg, gantt_text, paging_report, schedule_report
from .scheduler import (
    ProcessMetrics,
    average_metrics,
    compute_metrics,
    context_switches,
    fcfs,
    priority_schedule,
    round_robin,
    sjf,
    srtf,
)

__all__ = [
    "AGING_WORKLOAD",
    "BELADY_REFERENCE_STRING",
    "CLASSIC_REFERENCE_STRING",
    "CLASSIC_WORKLOAD",
    "IDLE_WORKLOAD",
    "PRIORITY_WORKLOAD",
    "SRTF_WORKLOAD",
    "PagingResult",
    "Process",
    "ProcessMetrics",
    "average_metrics",
    "belady_anomaly",
    "blocked_processes",
    "compute_metrics",
    "context_switches",
    "fcfs",
    "fifo",
    "find_cycle",
    "gantt_svg",
    "gantt_text",
    "has_deadlock",
    "lru",
    "optimal",
    "paging_report",
    "priority_schedule",
    "round_robin",
    "schedule_report",
    "seeded_workload",
    "sjf",
    "srtf",
]

__version__ = "1.0.0"
