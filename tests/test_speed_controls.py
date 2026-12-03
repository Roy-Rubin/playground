from types import SimpleNamespace

import pytest

from rhythm_toy.app import RhythmToy


@pytest.fixture
def speed_toy(monkeypatch):
    sent = []
    monkeypatch.setattr('rhythm_toy.app.ui.run_javascript', sent.append)
    toy = RhythmToy()
    toy.bpm_label = SimpleNamespace(text='100')
    toy.slower_button = SimpleNamespace(set_enabled=lambda enabled: setattr(toy, 'slower_enabled', enabled))
    toy.faster_button = SimpleNamespace(set_enabled=lambda enabled: setattr(toy, 'faster_enabled', enabled))
    return toy, sent


@pytest.mark.parametrize('requested, expected, slower, faster', [
    (20, 40, False, True),
    (120, 120, True, True),
    (250, 200, True, False),
])
def test_speed_change_keeps_readout_audio_and_bounds_in_sync(speed_toy, requested, expected, slower, faster):
    toy, sent = speed_toy
    toy.is_playing = True
    toy.set_bpm(requested)
    assert toy.bpm == expected
    assert toy.bpm_label.text == str(expected)
    assert toy.slower_enabled is slower
    assert toy.faster_enabled is faster
    assert sent == [f'window.rhythmToy?.setBpm?.({expected});']


def test_keyboard_speed_controls_share_five_bpm_steps_and_bounds(speed_toy):
    toy, _ = speed_toy
    toy.handle_shortcut('faster')
    assert toy.bpm == 105
    toy.handle_shortcut('slower')
    assert toy.bpm == 100
    toy.set_bpm(40)
    toy.handle_shortcut('slower')
    assert toy.bpm == 40
    toy.set_bpm(200)
    toy.handle_shortcut('faster')
    assert toy.bpm == 200
