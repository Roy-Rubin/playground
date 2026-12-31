from rhythm_toy.app import RhythmToy
from shared.rhythm import BeatState


def test_bpm_range_and_keyboard_step(monkeypatch):
    scripts = []
    monkeypatch.setattr('rhythm_toy.app.ui.run_javascript', scripts.append)
    toy = RhythmToy()
    class Label:
        text = ''
        def set_enabled(self, value): pass
    toy.bpm_label = Label()
    toy.slower_button = Label()
    toy.faster_button = Label()
    toy.handle_shortcut('faster')
    assert toy.bpm == 110
    toy.set_bpm(999)
    assert toy.bpm == 150
    toy.set_bpm(-10)
    assert toy.bpm == 50


def test_more_closes_to_four_and_preserves_playback(monkeypatch):
    scripts = []
    monkeypatch.setattr('rhythm_toy.app.ui.run_javascript', scripts.append)
    toy = RhythmToy()
    class Button:
        text = ''
        def set_visibility(self, value): pass
    toy.play_button = Button()
    toy.more_button = Button()
    toy.more_panel = Button()
    monkeypatch.setattr(toy, 'render_beats', lambda: None)
    toy.more_open = True
    toy.is_playing = True
    toy.pattern = [BeatState.ACCENT, BeatState.NORMAL, BeatState.NORMAL]
    toy.toggle_more()
    assert not toy.more_open
    assert len(toy.pattern) == 4
    assert toy.is_playing
    assert any('rhythmToy.start(' in script for script in scripts)


def test_three_beats_use_fixed_four_clicks(monkeypatch):
    scripts = []
    monkeypatch.setattr('rhythm_toy.app.ui.run_javascript', scripts.append)
    toy = RhythmToy()
    class Button:
        text = ''
    toy.play_button = Button()
    toy.more_open = True
    monkeypatch.setattr(toy, 'render_beats', lambda: None)
    toy.set_count(3)
    toy.start()
    assert len(toy.pattern) == 3
    assert any('startTogether(' in script and ', 4, 100' in script for script in scripts)
