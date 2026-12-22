"""Report rendering and CLI tests."""

import pytest

from ossim.cli import main
from ossim.paging import CLASSIC_REFERENCE_STRING, fifo
from ossim.processes import CLASSIC_WORKLOAD
from ossim.report import gantt_svg, gantt_text, paging_report, schedule_report
from ossim.scheduler import fcfs

CLASSIC = list(CLASSIC_WORKLOAD)


def test_gantt_text_format():
    assert gantt_text(fcfs(CLASSIC)) == "| P1 0-5 | P2 5-8 | P3 8-16 | P4 16-22 |"


def test_schedule_report_contains_averages():
    report = schedule_report("FCFS", fcfs(CLASSIC), CLASSIC)
    assert "avg waiting 5.75" in report
    assert "context switches 3" in report


def test_gantt_svg_is_well_formed_enough():
    svg = gantt_svg(fcfs(CLASSIC), title="Gantt — FCFS")
    assert svg.startswith("<svg")
    assert svg.rstrip().endswith("</svg>")
    assert "P1" in svg and "22" in svg


def test_gantt_svg_rejects_empty_gantt():
    with pytest.raises(ValueError):
        gantt_svg([])


def test_paging_report_lists_faults():
    report = paging_report([fifo(CLASSIC_REFERENCE_STRING, 3)])
    assert "fifo" in report and "15" in report


def test_cli_demo_runs(capsys):
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "avg waiting 5.75" in out
    assert "Belady's anomaly" in out
    assert "P1 -> P2 -> P3 -> P1" in out


def test_cli_benchmark_runs(capsys):
    assert main(["benchmark"]) == 0
    out = capsys.readouterr().out
    assert "no single winner" in out
    assert "frames=5" in out


def test_cli_schedule_and_svg(tmp_path, capsys):
    svg_path = tmp_path / "gantt.svg"
    assert main(["schedule", "--algo", "sjf", "--svg", str(svg_path)]) == 0
    out = capsys.readouterr().out
    assert "P4 8-14" in out
    assert svg_path.read_text(encoding="utf-8").startswith("<svg")


def test_cli_paging(capsys):
    assert main(["paging", "--policy", "optimal", "--frames", "3"]) == 0
    assert "faults=9" in capsys.readouterr().out


def test_cli_deadlock(capsys):
    assert main(["deadlock"]) == 0
    out = capsys.readouterr().out
    assert "cycle: P1 -> P2 -> P3 -> P1" in out
    assert "safe graph cycle: None" in out


def test_cli_bad_quantum_returns_error_code(capsys):
    assert main(["schedule", "--algo", "rr", "--quantum", "0"]) == 2
    assert "error:" in capsys.readouterr().err
