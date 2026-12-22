"""Hand-checked page-replacement tests (textbook numbers)."""

import pytest

from ossim.paging import (
    BELADY_REFERENCE_STRING,
    CLASSIC_REFERENCE_STRING,
    belady_anomaly,
    fifo,
    lru,
    optimal,
)


def test_classic_string_three_frames_textbook_counts():
    # Silberschatz reference string, 3 frames: FIFO 15, LRU 12, Optimal 9.
    assert fifo(CLASSIC_REFERENCE_STRING, 3).faults == 15
    assert lru(CLASSIC_REFERENCE_STRING, 3).faults == 12
    assert optimal(CLASSIC_REFERENCE_STRING, 3).faults == 9


def test_faults_plus_hits_equals_references():
    for policy in (fifo, lru, optimal):
        result = policy(CLASSIC_REFERENCE_STRING, 3)
        assert result.faults + result.hits == len(CLASSIC_REFERENCE_STRING)
        assert result.references == len(CLASSIC_REFERENCE_STRING)
        assert len(result.trace) == len(CLASSIC_REFERENCE_STRING)


def test_beladys_anomaly_fifo_gets_worse_with_more_frames():
    counts = belady_anomaly()
    assert counts[3] == 9
    assert counts[4] == 10
    assert counts[4] > counts[3]


def test_belady_string_directly():
    assert fifo(BELADY_REFERENCE_STRING, 3).faults == 9
    assert fifo(BELADY_REFERENCE_STRING, 4).faults == 10


def test_optimal_never_faults_more_than_fifo_or_lru():
    for reference in (CLASSIC_REFERENCE_STRING, BELADY_REFERENCE_STRING):
        for frames in (1, 2, 3, 4, 5):
            best = optimal(reference, frames).faults
            assert best <= fifo(reference, frames).faults
            assert best <= lru(reference, frames).faults


def test_more_frames_never_hurt_lru_or_optimal():
    # LRU and Optimal are stack algorithms: faults are non-increasing
    # as frames grow (unlike FIFO — see the anomaly test above).
    for policy in (lru, optimal):
        counts = [policy(CLASSIC_REFERENCE_STRING, f).faults for f in range(1, 7)]
        assert counts == sorted(counts, reverse=True)


def test_enough_frames_means_one_fault_per_distinct_page():
    reference = (1, 2, 3, 1, 2, 3, 1)
    for policy in (fifo, lru, optimal):
        assert policy(reference, 3).faults == 3


def test_single_frame_faults_on_every_change():
    reference = (1, 1, 2, 2, 1)
    for policy in (fifo, lru, optimal):
        result = policy(reference, 1)
        assert result.faults == 3
        assert result.hits == 2


def test_fifo_trace_hand_checked():
    # 1,2,3 fill the frames; 4 evicts 1 (oldest); 1 evicts 2.
    result = fifo((1, 2, 3, 4, 1), 3)
    assert result.trace == ((1,), (1, 2), (1, 2, 3), (2, 3, 4), (3, 4, 1))
    assert result.faults == 5


def test_lru_trace_hand_checked():
    # Touching 1 makes 2 the least-recently-used, so 4 evicts 2.
    result = lru((1, 2, 3, 1, 4), 3)
    assert result.trace[-1] == (3, 1, 4)
    assert result.faults == 4


def test_optimal_evicts_the_page_used_furthest_ahead():
    # Frames {1,2,3}; next reference 4 must evict 3, whose next use
    # is furthest away (1 is used next, then 2, then 3).
    result = optimal((1, 2, 3, 4, 1, 2, 3), 3)
    assert set(result.trace[3]) == {1, 2, 4}
    assert result.faults == 5  # 1,2,3,4, then 3 again at the end


def test_invalid_paging_inputs_are_rejected():
    with pytest.raises(ValueError):
        fifo(CLASSIC_REFERENCE_STRING, 0)
    with pytest.raises(ValueError):
        lru((), 3)
    with pytest.raises(ValueError):
        optimal((1, -1), 2)
    with pytest.raises(ValueError):
        fifo((1, "2"), 2)  # type: ignore[arg-type]


def test_paging_is_deterministic():
    assert fifo(CLASSIC_REFERENCE_STRING, 3) == fifo(CLASSIC_REFERENCE_STRING, 3)
    assert optimal(CLASSIC_REFERENCE_STRING, 4) == optimal(CLASSIC_REFERENCE_STRING, 4)
