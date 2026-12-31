# Playground

Small Python experiments for app and website ideas. The first is **Rhythm Toy**, a one-page musical-beat activity for toddlers.

## Run Rhythm Toy locally

```bash
uv sync --group dev
uv run python -m rhythm_toy.app
```

Open the local address printed in the terminal.

### VS Code Run and Debug

Open this repository folder in VS Code with `uv` available on your PATH and the
recommended Python and Python Debugger extensions installed. In **Run and Debug**,
select **Run Rhythm Toy**, then press **F5** to debug or **Ctrl+F5** to run without
debugging. Open the local address printed in the terminal; stop with **Shift+F5**.

Both launch configurations first run `uv sync --locked --group dev`, then launch
Python through `uv run python`. Select **Test Rhythm Toy** to debug the test suite.
The workspace defaults to the `.venv` interpreter for editor features; if you
previously selected another interpreter, use **Python: Select Interpreter** to
choose `.venv`.

Automatic server reload is disabled so breakpoints stay in one process. Restart
the launch after changing Python code.

## Rhythm Toy

- Use the large **Slower** and **Faster** buttons to choose 40–200 BPM in steps of 5.
- Choose a time signature from `2/4` to `16/4`.
- Tap each circle to cycle **Rest → Beat → Strong → Rest**: gray muted speaker,
  green music note, and coral star. The label and icon explain each mode as well as color.
- Press Play to hear and see the pattern.
- Follow the numbered circles and arrows from left to right, then loop back to 1.
  Long patterns scroll sideways; playback keeps the current beat in view.
- **Space** plays/pauses; **↑ / →** speed up and **↓ / ←** slow down.
  Shortcuts leave typing and native controls alone; Space on a focused button
  activates that button normally.

Beat sounds use a stronger base level and a clearer harmonic tone for normal
beats. Speed and beat changes apply during playback. The UI uses a larger rounded
system font without downloading fonts from another service.

All application source code is under `src/`. The app is implemented primarily with Python and NiceGUI. The small `src/rhythm_toy/audio.js` file schedules audio in the browser so the beat remains steady. Reusable rhythm logic and theme constants are in `src/shared/`.

### Play together

Open **Play together** to hear Bear's editable 2, 3, or 4 beats alongside 2–16 steady clicks. Both tracks start together and repeat over the same span: 3 over 4 places three evenly spaced Bear beats across four clicks. Speed sets the clicks per minute. Close the section to return to your original rhythm; changing a count stops playback and resets Bear's pattern to audible beats with a strong first beat. Tap a Bear circle to change it even during playback.

## Test

```bash
uv run pytest
node tests/test_keyboard.mjs
node tests/test_audio.cjs
```

For Chrome interaction, mobile layout, and rendered audio checks, see
`tests/browser_smoke.py`. It uses the existing project dependencies, an isolated
headless Chrome on debugging port 9223, and a temporary app server on port 8765.
