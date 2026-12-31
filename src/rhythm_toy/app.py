"""Single-screen Beat Bear rhythm toy for young children."""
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
    """Keep one editable rhythm visible while advanced metronome controls expand below it."""

    def __init__(self) -> None:
        self.bpm = 100
        self.pattern = make_measure(4)
        self.is_playing = False
        self.more_open = False
        self.beat_buttons = []
        self.play_button = None
        self.bpm_label = None
        self.slower_button = None
        self.faster_button = None

    def audio_pattern(self) -> list[str]:
        return [state.value for state in self.pattern]

    def start(self) -> None:
        self.is_playing = True
        self.play_button.text = 'Pause ⏸'
        pattern = self.audio_pattern()
        if self.more_open:
            ui.run_javascript(f'window.rhythmToy.startTogether({pattern!r}, 4, {self.bpm});')
        else:
            ui.run_javascript(f'window.rhythmToy.start({pattern!r}, {self.bpm});')

    def stop(self) -> None:
        self.is_playing = False
        if self.play_button:
            self.play_button.text = 'Play ▶'
        ui.run_javascript('window.rhythmToy?.stop();')
        self.highlight(-1)

    def toggle_playback(self) -> None:
        self.stop() if self.is_playing else self.start()

    def set_bpm(self, value: int) -> None:
        self.bpm = max(50, min(150, int(value)))
        self.bpm_label.text = str(self.bpm)
        self.slower_button.set_enabled(self.bpm > 50)
        self.faster_button.set_enabled(self.bpm < 150)
        ui.run_javascript(f'window.rhythmToy?.setBpm?.({self.bpm});')

    def handle_shortcut(self, action: str) -> None:
        if action == 'toggle':
            self.toggle_playback()
        elif action == 'faster':
            self.set_bpm(self.bpm + 10)
        elif action == 'slower':
            self.set_bpm(self.bpm - 10)

    def cycle_beat(self, index: int) -> None:
        self.pattern[index] = next_beat_state(self.pattern[index])
        if self.is_playing:
            pattern = self.audio_pattern()
            if self.more_open:
                ui.run_javascript(f'window.rhythmToy.updateTogether({pattern!r});')
            else:
                ui.run_javascript(f'window.rhythmToy.update({pattern!r}, {self.bpm});')
        self.render_beats()

    def set_count(self, count: int) -> None:
        """Switch beat count, keeping the metronome on its fixed four-click cycle."""
        if count == len(self.pattern):
            return
        self.pattern = [BeatState.ACCENT] + [BeatState.NORMAL] * (count - 1)
        self.render_beats()
        if self.is_playing:
            self.start()

    def toggle_more(self) -> None:
        """Closing More restores four beats and silences only the metronome."""
        self.more_open = not self.more_open
        self.more_panel.set_visibility(self.more_open)
        self.more_button.text = 'Less ▲' if self.more_open else 'More ▼'
        if not self.more_open:
            self.pattern = make_measure(4)
            self.render_beats()
        if self.is_playing:
            self.start()

    def render_beats(self) -> None:
        self.beat_row.clear()
        self.beat_buttons.clear()
        with self.beat_row:
            for index, state in enumerate(self.pattern):
                icon, label = BEAT_MODES[state]
                with ui.column().classes('beat-step items-center'):
                    ui.label(str(index + 1)).classes('beat-number')
                    button = ui.button(label, icon=icon, color=None,
                        on_click=lambda i=index: self.cycle_beat(i))
                    button.classes(f'beat {state.value}').props(
                        f'aria-label="Beat {index + 1}: {label}. Tap to change."')
                    self.beat_buttons.append(button)

    def highlight(self, index: int) -> None:
        for position, button in enumerate(self.beat_buttons):
            button.classes(remove='playing')
            if position == index:
                button.classes('playing')

    def build(self) -> None:
        assets = Path(__file__).parent
        version = max((assets / name).stat().st_mtime_ns for name in
                      ('styles.css', 'audio.js', 'keyboard.js'))
        ui.add_head_html(f'<link rel="stylesheet" href="/static/styles.css?v={version}">')
        ui.add_head_html(f'<script src="/static/audio.js?v={version}"></script>')
        ui.add_head_html(f'<script src="/static/keyboard.js?v={version}"></script>')
        ui.on('rhythm-beat', lambda e: self.highlight(e.args['index']))
        ui.on('rhythm-together', lambda e: self.highlight(e.args['beat']) if e.args['beat'] >= 0 else None)
        ui.on('rhythm-shortcut', lambda e: self.handle_shortcut(e.args['action']))

        with ui.column().classes('hero single-screen items-center'):
            with ui.row().classes('app-header items-center justify-center'):
                ui.image(WAVING_BEAR_GIF).classes('helper')
                ui.label('Beat Bear 🐻').classes('app-title')
            ui.label('Tap the circles to make your rhythm!').classes('intro')
            self.beat_row = ui.row().classes('beat-row')
            self.render_beats()
            with ui.row().classes('main-controls items-center justify-center'):
                self.play_button = ui.button('Play ▶', on_click=self.toggle_playback).classes('big-button play-button')
                with ui.row().classes('speed-controls items-center'):
                    self.slower_button = ui.button('−', on_click=lambda: self.set_bpm(self.bpm - 10)).classes('speed-button').props('aria-label="Slower by 10 BPM"')
                    with ui.column().classes('items-center bpm-readout'):
                        self.bpm_label = ui.label('100').classes('speed-readout')
                        ui.label('BPM').classes('speed-caption')
                    self.faster_button = ui.button('+', on_click=lambda: self.set_bpm(self.bpm + 10)).classes('speed-button').props('aria-label="Faster by 10 BPM"')
            self.more_button = ui.button('More ▼', on_click=self.toggle_more).classes('more-button')
            with ui.column().classes('advanced-panel items-center') as self.more_panel:
                ui.label('Play with the metronome').classes('control-heading')
                ui.label('Four steady clicks, every time.').classes('section-copy')
                with ui.row().classes('count-choices justify-center'):
                    ui.button('3 beats', on_click=lambda: self.set_count(3)).classes('count-button')
                    ui.button('4 beats', on_click=lambda: self.set_count(4)).classes('count-button')
            self.more_panel.set_visibility(False)
            with ui.row().classes('app-footer justify-center items-center'):
                with ui.dialog() as help_dialog, ui.card().classes('parent-dialog'):
                    ui.label('For grown-ups').classes('section-heading')
                    ui.label('Tap a circle to cycle through Rest, Beat, and Strong. Press Play to hear the pattern.')
                    ui.label('BPM changes speed in steps of 10, from 50 to 150. Space toggles playback; arrow keys adjust speed.')
                    ui.label('Open More for a four-click metronome. Three beats fit evenly into the same four-click cycle. Close More to return to four beats and silence the clicks.')
                    ui.button('Close', on_click=help_dialog.close)
                ui.button('ⓘ Parent information', on_click=help_dialog.open).props('flat').classes('help-button')

def main() -> None:
    """Launch the local Beat Bear website."""
    app.add_static_files('/static', str(Path(__file__).parent))
    ui.run(root=lambda: RhythmToy().build(), title='Beat Bear', favicon='🐻',
           host='127.0.0.1', reload=False)

if __name__ in {'__main__', '__mp_main__'}:
    main()
