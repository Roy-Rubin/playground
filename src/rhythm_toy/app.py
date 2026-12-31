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

PATTERN_PRESETS = {
    'Steady beat': [BeatState.ACCENT, BeatState.NORMAL, BeatState.NORMAL, BeatState.NORMAL],
    'March': [BeatState.ACCENT, BeatState.NORMAL, BeatState.ACCENT, BeatState.NORMAL],
    'Quiet–loud': [BeatState.ACCENT, BeatState.OFF, BeatState.NORMAL, BeatState.OFF],
}


class RhythmToy:
    """Owns page state and coordinates the visual and audio rhythm loops."""

    def __init__(self) -> None:
        self.bpm = 100
        self.pattern = make_measure(4)
        self.is_playing = False
        self.together_mode = False
        self.together_pattern = [BeatState.ACCENT, BeatState.NORMAL, BeatState.NORMAL]
        self.click_count = 4
        self.together_buttons = []
        self.click_markers = []
        self.beat_buttons: list[ui.button] = []
        self.play_button: ui.button | None = None
        self.beat_count_label: ui.label | None = None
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
        """Reset the pattern when the child chooses a new number of beat spaces."""
        self.stop()
        self.pattern = make_measure(value)
        if self.beat_count_label:
            self.beat_count_label.text = f'{value} beats'
        self.render_beats()

    def apply_preset(self, name: str) -> None:
        """Load a short, recognisable rhythm that a child can then edit."""
        self.stop()
        self.pattern = list(PATTERN_PRESETS[name])
        if self.beat_count_label:
            self.beat_count_label.text = f'{len(self.pattern)} beats'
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
        self.play_button.text = 'Pause rhythm'
        pattern = [state.value for state in self.pattern]
        if self.together_mode:
            pattern = [state.value for state in self.together_pattern]
            ui.run_javascript(f'window.rhythmToy.startTogether({pattern!r}, {self.click_count}, {self.bpm});')
        else:
            ui.run_javascript(f'window.rhythmToy.start({pattern!r}, {self.bpm});')

    def stop(self) -> None:
        """Stop the browser loop and clear its visual indicator."""
        self.is_playing = False
        if self.play_button:
            self.play_button.text = 'Play rhythm ▶'
        ui.run_javascript('window.rhythmToy?.stop();')
        self.highlight(-1)
        self.highlight_together(-1, -1)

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

    def set_together_mode(self, enabled: bool) -> None:
        """Switch activities without losing either pattern."""
        self.stop()
        self.together_mode = enabled
        self.make_card.set_visibility(not enabled)
        self.original_controls.set_visibility(not enabled)
        self.original_hint.set_visibility(not enabled)

    def set_together_counts(self, *, beats: int | None = None, clicks: int | None = None) -> None:
        self.stop()
        if clicks is not None:
            self.click_count = clicks
        count = beats if beats is not None else len(self.together_pattern)
        self.together_pattern = [BeatState.ACCENT, *([BeatState.NORMAL] * (count - 1))]
        self.render_together()

    def cycle_together_beat(self, index: int) -> None:
        self.together_pattern[index] = next_beat_state(self.together_pattern[index])
        if self.is_playing:
            pattern = [state.value for state in self.together_pattern]
            ui.run_javascript(f'window.rhythmToy.updateTogether({pattern!r});')
        self.render_together()

    def render_together(self) -> None:
        self.together_track.clear()
        self.together_buttons.clear()
        self.click_markers.clear()
        with self.together_track:
            ui.label('🐻 Bear’s rhythm — tap a circle').classes('track-label')
            with ui.element('div').classes('together-line bear-line').style(f'min-width: {max(520, self.click_count * 52)}px').props('role="group" aria-label="Bear rhythm"'):
                for index, state in enumerate(self.together_pattern):
                    icon, label = BEAT_MODES[state]
                    next_label = BEAT_MODES[next_beat_state(state)][1]
                    with ui.element('div').classes('together-position').style(f'left: {index * 100 / len(self.together_pattern)}%'):
                        button = ui.button(label, icon=icon, color=None,
                                           on_click=lambda i=index: self.cycle_together_beat(i))
                        button.classes(f'beat together-beat {state}').props(
                            f'aria-label="Bear beat {index + 1}: {label}. Tap for {next_label}."')
                        self.together_buttons.append(button)
            ui.label('● Steady clicks — start together, then meet again!').classes('track-label')
            with ui.element('div').classes('together-line click-line').style(f'min-width: {max(520, self.click_count * 52)}px').props('role="group" aria-label="Steady clicks"'):
                for index in range(self.click_count):
                    with ui.element('div').classes('together-position').style(f'left: {index * 100 / self.click_count}%'):
                        marker = ui.label(str(index + 1)).classes('click-marker').props(
                            f'aria-label="Steady click {index + 1}"')
                        self.click_markers.append(marker)

    def highlight_together(self, beat: int, click: int) -> None:
        for index, button in enumerate(self.together_buttons):
            button.classes(remove='playing')
            if index == beat:
                button.classes('playing')
        for index, marker in enumerate(self.click_markers):
            marker.classes(remove='playing')
            if index == click:
                marker.classes('playing')

    def reset_current(self) -> None:
        if self.together_mode:
            self.set_together_counts()
        else:
            self.set_measure_length(len(self.pattern))

    def build_original_controls(self) -> None:
        with ui.row().classes('preset-controls w-full justify-center'):
            for name in PATTERN_PRESETS:
                ui.button(name, on_click=lambda preset=name: self.apply_preset(preset)).classes('preset-button').props('outline')
        with ui.column().classes('adjust-group items-center'):
            ui.label('Number of beats').classes('control-heading')
            with ui.row().classes('beat-count-controls justify-center'):
                for count in (2, 3, 4):
                    ui.button(str(count), on_click=lambda value=count: self.set_measure_length(value)).classes('count-button')
            ui.select(label='More beats', value=None, options={count: str(count) for count in range(5, 17)},
                      on_change=lambda event: self.set_measure_length(int(event.value))).props('outlined').classes('measure-select')
            ui.label('Grown-up note: 4 beats are written 4/4.').classes('grownup-note')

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
        ui.on('rhythm-together', lambda event: self.highlight_together(event.args['beat'], event.args['click']))

        with ui.column().classes('hero w-full items-center q-pa-md'):
            with ui.row().classes('app-header items-center justify-center q-gutter-sm'):
                ui.image(WAVING_BEAR_GIF).classes('helper')
                with ui.column().classes('items-start'):
                    ui.label('Beat Bear').classes('text-h4 text-weight-bold')
                    ui.label('Tap a circle. Make a rhythm. Press Play!').classes('text-subtitle1')

            with ui.card().classes('make-card w-full') as self.make_card:
                with ui.row().classes('section-heading-row w-full items-center justify-between'):
                    with ui.column().classes('items-start'):
                        ui.label('1. Make your rhythm').classes('section-heading')
                        ui.label('Each circle is one place in the beat.').classes('section-copy')
                    self.beat_count_label = ui.label('4 beats').classes('beat-count-label')
                ui.label('Follow the path, then loop back to the start.').classes('progression-hint')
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

            with ui.expansion('Play together', icon='groups', on_value_change=lambda event: self.set_together_mode(event.value)).classes('together-card w-full'):
                ui.label('Listen to Bear and the steady clicks. Can you clap with Bear?').classes('section-copy')
                with ui.row().classes('together-controls items-center'):
                    ui.select({n: str(n) for n in (2, 3, 4)}, value=3, label='Bear beats',
                              on_change=lambda event: self.set_together_counts(beats=int(event.value))).props('outlined').classes('together-select')
                    ui.select({n: str(n) for n in range(2, 17)}, value=4, label='Steady clicks',
                              on_change=lambda event: self.set_together_counts(clicks=int(event.value))).props('outlined').classes('together-select')
                self.together_track = ui.column().classes('together-track w-full')
                self.render_together()

            with ui.column().classes('play-area items-center'):
                ui.label('2. Hear it').classes('section-heading')
                self.play_button = ui.button('Play rhythm ▶', on_click=self.toggle_playback).classes('big-button play-button').props('color=primary')
                ui.label('Can you clap along with the glowing circle?').classes('movement-prompt')
                ui.button('Start over', on_click=self.reset_current).classes('reset-button').props('flat')

            with ui.card().classes('adjust-card w-full'):
                ui.label('3. Try something new').classes('section-heading')
                self.original_hint = ui.label('Pick an idea, then change any circle you want.').classes('section-copy')
                with ui.column().classes('w-full items-center') as self.original_controls:
                    self.build_original_controls()
                ui.separator().classes('adjust-divider')
                with ui.row().classes('adjust-controls w-full justify-around items-start'):
                    with ui.column().classes('adjust-group items-center'):
                        ui.label('Speed').classes('control-heading')
                        with ui.row().classes('speed-controls items-center justify-center'):
                            self.slower_button = ui.button(
                                'Slower', icon='remove', color=None,
                                on_click=lambda: self.set_bpm(self.bpm - 5),
                            ).classes('speed-button slower-button').props('aria-label="Slower by 5 beats per minute"')
                            with ui.column().classes('speed-display items-center'):
                                self.bpm_label = ui.label(str(self.bpm)).classes('speed-readout').props(
                                    'aria-live="polite" aria-label="Speed in beats per minute"'
                                )
                                ui.label('medium speed').classes('speed-caption')
                            self.faster_button = ui.button(
                                'Faster', icon='add', color=None,
                                on_click=lambda: self.set_bpm(self.bpm + 5),
                            ).classes('speed-button faster-button').props('aria-label="Faster by 5 beats per minute"')

            with ui.expansion('Grown-up help', icon='help_outline').classes('grownup-help w-full'):
                ui.label('In Play together, 3 over 4 means three evenly spaced Bear beats during four steady clicks. Both start together and meet again at the next cycle. Speed sets the clicks per minute.').classes('grownup-copy')
                ui.label('The beat spaces represent quarter-note counts. Three spaces are 3/4; four spaces are 4/4.').classes('grownup-copy')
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
    ui.run(root=lambda: RhythmToy().build(), title='Beat Bear', favicon='🐻',
           host='127.0.0.1', reload=False)


if __name__ in {'__main__', '__mp_main__'}:
    main()
