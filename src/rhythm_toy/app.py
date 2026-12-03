"""Single-page NiceGUI rhythm toy for toddlers."""

from __future__ import annotations

from pathlib import Path

from nicegui import app, ui

from shared.animal_gif import WAVING_BEAR_GIF
from shared.rhythm import BeatState, make_measure, next_beat_state


BEAT_MODES = {
    BeatState.OFF: ('volume_off', 'Rest'),
    BeatState.NORMAL: ('music_note', 'Beat'),
    BeatState.ACCENT: ('star', 'Strong'),
}


class RhythmToy:
    """Owns page state and coordinates the visual and audio rhythm loops."""

    def __init__(self) -> None:
        self.bpm = 100
        self.pattern = make_measure(4)
        self.is_playing = False
        self.beat_buttons: list[ui.button] = []
        self.play_button: ui.button | None = None
        self.time_signature_label: ui.label | None = None
        self.bpm_label: ui.label | None = None
        self.slower_button: ui.button | None = None
        self.faster_button: ui.button | None = None

    def set_bpm(self, value: int | float | None) -> None:
        """Keep every speed control and the running rhythm in sync."""
        if value is None:
            return
        bpm = max(40, min(200, int(value)))
        self.bpm = bpm
        if self.bpm_label is not None:
            self.bpm_label.text = str(bpm)
        if self.slower_button is not None:
            self.slower_button.set_enabled(bpm > 40)
        if self.faster_button is not None:
            self.faster_button.set_enabled(bpm < 200)
        ui.run_javascript(f'window.rhythmToy?.setBpm?.({bpm});')

    def handle_shortcut(self, action: str) -> None:
        """Use the same actions for keyboard and pointer controls."""
        if action == 'toggle':
            self.toggle_playback()
        elif action == 'faster':
            self.set_bpm(self.bpm + 5)
        elif action == 'slower':
            self.set_bpm(self.bpm - 5)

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
        if self.is_playing:
            pattern = [state.value for state in self.pattern]
            ui.run_javascript(f'window.rhythmToy.update({pattern!r}, {self.bpm});')
        self.render_beats()

    def render_beats(self) -> None:
        """Refresh only the interactive beat buttons."""
        self.beat_row.clear()
        self.beat_buttons.clear()
        with self.beat_row:
            for index, state in enumerate(self.pattern):
                icon, label = BEAT_MODES[state]
                next_label = BEAT_MODES[next_beat_state(state)][1]
                with ui.element('div').classes('beat-step'):
                    ui.label(str(index + 1)).classes('beat-number')
                    button = ui.button(label, icon=icon, color=None,
                                       on_click=lambda i=index: self.cycle_beat(i))
                    button.classes(f'beat {state}').props(
                        f'aria-label="Beat {index + 1}: {label}. Tap for {next_label}."'
                    )
                    button.tooltip(f'{label} → tap for {next_label}')
                    self.beat_buttons.append(button)
                    ui.icon('replay' if index == len(self.pattern) - 1 else 'arrow_forward').classes(
                        'beat-direction'
                    ).props('aria-hidden="true"')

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
            button.props(remove='aria-current')
            if position == index:
                button.classes('playing')
                button.props('aria-current="true"')
                # Keep the active beat visible without moving the page vertically.
                ui.run_javascript(f'''(() => {{
                    const beat = document.getElementById('c{button.id}');
                    const track = beat?.closest('.beat-row');
                    if (!track) return;
                    const box = beat.getBoundingClientRect();
                    const bounds = track.getBoundingClientRect();
                    if (box.left < bounds.left + 12) {{
                        track.scrollLeft += box.left - bounds.left - 12;
                    }} else if (box.right > bounds.right - 12) {{
                        track.scrollLeft += box.right - bounds.right + 12;
                    }}
                }})();''')

    def build(self) -> None:
        """Build the one-page interface."""
        # Refresh browser assets after local edits instead of using hour-old CSS/JS.
        assets = Path(__file__).parent
        version = max((assets / name).stat().st_mtime_ns
                      for name in ('styles.css', 'audio.js', 'keyboard.js'))
        ui.add_head_html(f'<link rel="stylesheet" href="/static/styles.css?v={version}">')
        ui.add_head_html(f'<script src="/static/audio.js?v={version}"></script>')
        ui.add_head_html(f'<script src="/static/keyboard.js?v={version}"></script>')
        ui.on('rhythm-beat', lambda event: self.highlight(event.args['index']))
        ui.on('rhythm-shortcut', lambda event: self.handle_shortcut(event.args['action']))

        with ui.column().classes('hero w-full items-center q-pa-md'):
            with ui.row().classes('items-center justify-center q-gutter-sm'):
                ui.image(WAVING_BEAR_GIF).classes('helper')
                with ui.column().classes('items-start'):
                    ui.label('Hello, rhythm friend!').classes('text-h4 text-weight-bold')
                    ui.label('Tap the circles, then press Play.').classes('text-subtitle1')

            with ui.card().classes('control-card w-full'):
                ui.label('Choose your speed').classes('control-heading')
                with ui.row().classes('speed-controls w-full items-center justify-center'):
                    self.slower_button = ui.button(
                        'Slower', icon='remove', color=None,
                        on_click=lambda: self.set_bpm(self.bpm - 5),
                    ).classes('speed-button slower-button').props('aria-label="Slower by 5 beats per minute"')
                    with ui.column().classes('speed-display items-center'):
                        self.bpm_label = ui.label(str(self.bpm)).classes('speed-readout').props(
                            'aria-live="polite" aria-label="Speed in beats per minute"'
                        )
                        ui.label('beats / minute').classes('speed-unit')
                    self.faster_button = ui.button(
                        'Faster', icon='add', color=None,
                        on_click=lambda: self.set_bpm(self.bpm + 5),
                    ).classes('speed-button faster-button').props('aria-label="Faster by 5 beats per minute"')
                with ui.row().classes('w-full justify-around items-center q-gutter-md'):
                    ui.select(label='Time signature', value=4,
                              options={count: f'{count}/4' for count in range(2, 17)},
                              on_change=lambda event: self.set_measure_length(int(event.value))).props('outlined').classes('measure-select')
                    self.time_signature_label = ui.label('4/4').classes('text-h5 text-weight-bold')

            ui.label('Follow the arrows → then back to beat 1').classes('progression-hint')
            self.beat_row = ui.row().classes('beat-row').props(
                'role="group" aria-label="Beat pattern, moving left to right. Swipe for more beats."'
            )
            self.render_beats()
            with ui.row().classes('beat-legend'):
                for icon, label in BEAT_MODES.values():
                    with ui.row().classes('items-center q-gutter-xs'):
                        ui.icon(icon).props('aria-hidden="true"')
                        ui.label(label)
            ui.label('Tap a circle: Rest → Beat → Strong → Rest').classes('progression-hint')

            with ui.row().classes('q-gutter-md justify-center'):
                self.play_button = ui.button('Play ▶', on_click=self.toggle_playback).classes('big-button').props('color=primary')
                ui.button('Start over', on_click=lambda: self.set_measure_length(len(self.pattern))).classes('big-button').props('outline color=primary')

            ui.html(
                '<span><kbd>Space</kbd> Play / pause</span>'
                '<span><kbd>↑</kbd> <kbd>→</kbd> Faster</span>'
                '<span><kbd>↓</kbd> <kbd>←</kbd> Slower</span>'
            ).classes('keyboard-hints').props('aria-label="Keyboard controls"')


def main() -> None:
    """Run the rhythm toy locally."""
    static_path = Path(__file__).parent
    app.add_static_files('/static', str(static_path))
    # Create UI state per browser page instead of re-executing the module.
    ui.run(root=lambda: RhythmToy().build(), title='Rhythm Toy', favicon='🎵',
           host='127.0.0.1', reload=False)


if __name__ in {'__main__', '__mp_main__'}:
    main()
