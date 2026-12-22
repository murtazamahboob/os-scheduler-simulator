"""Benchmark: every scheduler and paging policy on the same inputs.

Run: python examples/benchmark.py   (or: ossim benchmark)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ossim.cli import cmd_benchmark  # noqa: E402


class _Args:
    pass


def main() -> None:
    raise SystemExit(cmd_benchmark(_Args()))


if __name__ == "__main__":
    main()
