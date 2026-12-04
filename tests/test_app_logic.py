from rhythm_toy.app import BEAT_MODES, PATTERN_PRESETS, RhythmToy
from shared.rhythm import BeatState


def test_beat_modes_explain_sound_without_relying_on_color() -> None:
    assert set(BEAT_MODES) == set(BeatState)
    assert len({icon for icon, _ in BEAT_MODES.values()}) == 3
    assert {label for _, label in BEAT_MODES.values()} == {'Rest', 'Beat', 'Strong'}


def test_editing_a_running_beat_updates_audio(monkeypatch) -> None:
    scripts = []
    monkeypatch.setattr('rhythm_toy.app.ui.run_javascript', scripts.append)
    toy = RhythmToy()
    monkeypatch.setattr(toy, 'render_beats', lambda: None)
    toy.is_playing = True

    toy.cycle_beat(1)

    assert toy.pattern[1] == BeatState.NORMAL
    assert scripts == ["window.rhythmToy.update(['accent', 'normal', 'off', 'off'], 100);"]


def test_editing_a_stopped_beat_does_not_start_audio(monkeypatch) -> None:
    scripts = []
    monkeypatch.setattr('rhythm_toy.app.ui.run_javascript', scripts.append)
    toy = RhythmToy()
    monkeypatch.setattr(toy, 'render_beats', lambda: None)

    toy.cycle_beat(1)

    assert toy.pattern[1] == BeatState.NORMAL
    assert scripts == []


def test_preset_loads_a_editable_pattern(monkeypatch) -> None:
    toy = RhythmToy()
    monkeypatch.setattr(toy, 'stop', lambda: None)
    monkeypatch.setattr(toy, 'render_beats', lambda: None)

    toy.apply_preset('March')

    assert toy.pattern == PATTERN_PRESETS['March']
    assert toy.pattern is not PATTERN_PRESETS['March']
