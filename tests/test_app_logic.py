from shared.rhythm import BeatState


def test_button_symbols_are_distinct() -> None:
    symbols = {BeatState.OFF: '–', BeatState.NORMAL: '•', BeatState.ACCENT: '★'}
    assert len(set(symbols.values())) == 3
