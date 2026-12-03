"""Single-page NiceGUI rhythm toy for toddlers."""

from __future__ import annotations

from pathlib import Path

from nicegui import app, ui

from shared.animal_gif import WAVING_BEAR_GIF
from shared.rhythm import BeatState, make_measure, next_beat_state


class RhythmToy:
    """Owns page state and coordinates the visual and audio rhythm loops."""

    def __init__(self) -> None:
        self.bpm = 100
        self.pattern = make_measure(4)
        self.is_playing = False
        self.beat_buttons: list[ui.button] = []
        self.play_button: ui.button | None = None
        self.time_signature_label: ui.label | None = None

    def set_measure_length(self, value: int) -> None:
        """Reset the pattern when the child chooses a new number of beats."""
        self.stop()
        self.pattern = make_measure(value)
        if self.time_signature_label:
            self.time_signature_label.text = f'{value}/4'
        self.render_beats()

    def cycle_beat(self, index: int) -> None:
        """Move a beat through off, normal, and accent states."""
        self.pattern[index] = next_beat_state(self.pattern[index])
        self.render_beats()

    def render_beats(self) -> None:
        """Refresh only the interactive beat buttons."""
        self.beat_row.clear()
        self.beat_buttons.clear()
        with self.beat_row:
            for index, state in enumerate(self.pattern):
                label = {BeatState.OFF: '–', BeatState.NORMAL: '•', BeatState.ACCENT: '★'}[state]
                button = ui.button(label, on_click=lambda i=index: self.cycle_beat(i))
                button.classes(f'beat {state}')
                button.tooltip('Tap: off, sound, strong sound')
                self.beat_buttons.append(button)

    def start(self) -> None:
        """Start one local browser audio loop using the current settings."""
        self.is_playing = True
        self.play_button.text = 'Pause'
        pattern = [state.value for state in self.pattern]
        ui.run_javascript(
            f'window.rhythmToy.start({pattern!r}, {self.bpm});'
        )

    def stop(self) -> None:
        """Stop the browser loop and clear its visual indicator."""
        self.is_playing = False
        if self.play_button:
            self.play_button.text = 'Play ▶'
        ui.run_javascript('window.rhythmToy?.stop();')
        self.highlight(-1)

    def toggle_playback(self) -> None:
        """Start or stop playback."""
        self.stop() if self.is_playing else self.start()

    def highlight(self, index: int) -> None:
        """Show which beat is currently passing, without altering its state."""
        for position, button in enumerate(self.beat_buttons):
            button.classes(remove='playing')
            if position == index:
                button.classes('playing')

    def build(self) -> None:
        """Build the one-page interface."""
        ui.add_head_html('<link rel="stylesheet" href="/static/styles.css">')
        ui.add_head_html('<script src="/static/audio.js"></script>')
        ui.on('rhythm-beat', lambda event: self.highlight(event.args['index']))

        with ui.column().classes('hero w-full items-center q-pa-md'):
            with ui.row().classes('items-center justify-center q-gutter-sm'):
                ui.image(WAVING_BEAR_GIF).classes('helper')
                with ui.column().classes('items-start'):
                    ui.label('Hello, rhythm friend!').classes('text-h4 text-weight-bold')
                    ui.label('Tap the circles, then press Play.').classes('text-subtitle1')

            with ui.card().classes('control-card w-full'):
                with ui.row().classes('w-full justify-around items-center q-gutter-md'):
                    ui.number('Speed (BPM)', value=self.bpm, min=40, max=200, step=1,
                              on_change=lambda event: setattr(self, 'bpm', int(event.value))).props('outlined')
                    ui.select(label='Time signature', value=4,
                              options={count: f'{count}/4' for count in range(2, 17)},
                              on_change=lambda event: self.set_measure_length(int(event.value))).props('outlined')
                    self.time_signature_label = ui.label('4/4').classes('text-h5 text-weight-bold')

            self.beat_row = ui.row().classes('beat-row')
            self.render_beats()

            with ui.row().classes('q-gutter-md justify-center'):
                self.play_button = ui.button('Play ▶', on_click=self.toggle_playback).classes('big-button').props('color=primary')
                ui.button('Start over', on_click=lambda: self.set_measure_length(len(self.pattern))).classes('big-button').props('outline color=primary')


def main() -> None:
    """Run the rhythm toy locally."""
    static_path = Path(__file__).parent
    app.add_static_files('/static', str(static_path))
    toy = RhythmToy()
    toy.build()
    ui.run(title='Rhythm Toy', favicon='🎵', host='127.0.0.1', reload=False)


if __name__ in {'__main__', '__mp_main__'}:
    main()
