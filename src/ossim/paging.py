"""Virtual-memory page replacement from scratch.

Implements FIFO, LRU and Optimal (Belady) replacement over a seeded
reference string, plus the classic Belady's-anomaly demonstration:
with FIFO, *more* frames can mean *more* page faults.
"""

from __future__ import annotations

from dataclasses import dataclass

# Textbook reference string (Silberschatz): with 3 frames FIFO faults
# 15 times, LRU 12 times and Optimal 9 times.
CLASSIC_REFERENCE_STRING: tuple[int, ...] = (
    7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1,
)

# Belady's anomaly string: FIFO faults 9 times with 3 frames but
# 10 times with 4 frames.
BELADY_REFERENCE_STRING: tuple[int, ...] = (
    1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5,
)


def _validate(reference: list[int] | tuple[int, ...], frames: int) -> list[int]:
    if not isinstance(frames, int) or isinstance(frames, bool) or frames <= 0:
        raise ValueError("frames must be a positive int")
    refs = list(reference)
    if not refs:
        raise ValueError("reference string must not be empty")
    for page in refs:
        if not isinstance(page, int) or isinstance(page, bool) or page < 0:
            raise ValueError("every page must be a non-negative int")
    return refs


@dataclass(frozen=True)
class PagingResult:
    policy: str
    frames: int
    faults: int
    hits: int
    # Snapshot of the frame contents after each reference, in order.
    trace: tuple[tuple[int, ...], ...]

    @property
    def references(self) -> int:
        return self.faults + self.hits

    @property
    def fault_rate(self) -> float:
        return self.faults / self.references


def fifo(reference: list[int] | tuple[int, ...], frames: int) -> PagingResult:
    """First-in, first-out: evict the page loaded earliest."""
    refs = _validate(reference, frames)
    loaded: list[int] = []  # oldest first
    faults = 0
    trace: list[tuple[int, ...]] = []
    for page in refs:
        if page in loaded:
            pass
        else:
            faults += 1
            if len(loaded) < frames:
                loaded.append(page)
            else:
                loaded.pop(0)
                loaded.append(page)
        trace.append(tuple(loaded))
    return PagingResult("fifo", frames, faults, len(refs) - faults, tuple(trace))


def lru(reference: list[int] | tuple[int, ...], frames: int) -> PagingResult:
    """Least-recently-used: evict the page unused for the longest time."""
    refs = _validate(reference, frames)
    loaded: list[int] = []  # least-recently-used first
    faults = 0
    trace: list[tuple[int, ...]] = []
    for page in refs:
        if page in loaded:
            loaded.remove(page)
            loaded.append(page)
        else:
            faults += 1
            if len(loaded) < frames:
                loaded.append(page)
            else:
                loaded.pop(0)
                loaded.append(page)
        trace.append(tuple(loaded))
    return PagingResult("lru", frames, faults, len(refs) - faults, tuple(trace))


def optimal(reference: list[int] | tuple[int, ...], frames: int) -> PagingResult:
    """Optimal (Belady): evict the page used furthest in the future.

    Unimplementable in a real OS (it needs the future), but it is the
    lower bound every real policy is measured against.
    """
    refs = _validate(reference, frames)
    loaded: list[int] = []
    faults = 0
    trace: list[tuple[int, ...]] = []
    for index, page in enumerate(refs):
        if page in loaded:
            pass
        else:
            faults += 1
            if len(loaded) < frames:
                loaded.append(page)
            else:
                future = refs[index + 1 :]

                def next_use(candidate: int) -> int:
                    try:
                        return future.index(candidate)
                    except ValueError:
                        return len(future) + 1  # never used again: evict first

                victim = max(loaded, key=next_use)
                loaded[loaded.index(victim)] = page
        trace.append(tuple(loaded))
    return PagingResult("optimal", frames, faults, len(refs) - faults, tuple(trace))


POLICIES = {"fifo": fifo, "lru": lru, "optimal": optimal}


def belady_anomaly(
    reference: list[int] | tuple[int, ...] = BELADY_REFERENCE_STRING,
) -> dict[int, int]:
    """FIFO fault counts for 1..5 frames on the anomaly string.

    The textbook result: 3 frames -> 9 faults, 4 frames -> 10 faults.
    More memory, more faults — the anomaly FIFO is famous for.
    """
    return {frames: fifo(reference, frames).faults for frames in range(1, 6)}
