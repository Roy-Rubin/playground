import pytest

from shared.rhythm import BeatState, beat_interval_seconds, make_measure, next_beat_state


def test_beat_states_cycle_in_order() -> None:
    assert next_beat_state(BeatState.OFF) is BeatState.NORMAL
    assert next_beat_state(BeatState.NORMAL) is BeatState.ACCENT
    assert next_beat_state(BeatState.ACCENT) is BeatState.OFF


def test_measure_starts_with_an_accent() -> None:
    assert make_measure(4) == [BeatState.ACCENT, BeatState.OFF, BeatState.OFF, BeatState.OFF]


def test_bpm_interval() -> None:
    assert beat_interval_seconds(120) == 0.5


@pytest.mark.parametrize('bpm', [39, 201])
def test_invalid_bpm_is_rejected(bpm: int) -> None:
    with pytest.raises(ValueError):
        beat_interval_seconds(bpm)
