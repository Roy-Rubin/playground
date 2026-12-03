"""Pure rhythm-domain logic shared by musical learning apps."""

from __future__ import annotations

from enum import StrEnum


class BeatState(StrEnum):
    """The sound mode of one position in a rhythm measure."""

    OFF = "off"
    NORMAL = "normal"
    ACCENT = "accent"


_NEXT_STATE = {
    BeatState.OFF: BeatState.NORMAL,
    BeatState.NORMAL: BeatState.ACCENT,
    BeatState.ACCENT: BeatState.OFF,
}


def next_beat_state(state: BeatState) -> BeatState:
    """Return the next state in the child-friendly tap cycle."""

    return _NEXT_STATE[state]


def beat_interval_seconds(bpm: int) -> float:
    """Return the duration of one quarter-note beat for a valid BPM value."""

    if not 40 <= bpm <= 200:
        raise ValueError("BPM must be between 40 and 200.")
    return 60 / bpm


def make_measure(beats_per_measure: int) -> list[BeatState]:
    """Make a measure with an accented first beat and remaining beats switched off."""

    if not 2 <= beats_per_measure <= 16:
        raise ValueError("Beats per measure must be between 2 and 16.")
    return [BeatState.ACCENT, *([BeatState.OFF] * (beats_per_measure - 1))]
