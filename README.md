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

## Beat Bear

The child-facing website uses a single, no-scroll play area. The main screen
always shows four editable beat circles, Play/Pause, and BPM controls.

- Tap a circle to cycle **Rest → Beat → Strong → Rest**.
- Tempo starts at **100 BPM**, ranges from **50 to 150 BPM**, and changes by **10**.
- **Space** toggles playback; **↑/→** speed up and **↓/←** slow down.
- **More** reveals three- or four-beat mode with a fixed four-click metronome.
  Three beats are spread evenly over the same four-click cycle.
- **Less** hides the metronome, restores four circles, and allows playback
  to continue.
- **Parent information** in the footer opens a help dialog.

The timing engine uses a single Web Audio clock and a short lookahead for both
the rhythm and the metronome to avoid accumulated JavaScript timer drift.
Audio timing and mobile fit should still be checked on real devices.

## Test

```bash
uv run pytest
node tests/test_keyboard.mjs
node tests/test_audio.cjs
```

For Chrome interaction and mobile layout checks, see
`tests/browser_smoke.py`. It uses the existing project dependencies, an isolated
headless Chrome on debugging port 9223, and a temporary app server on port 8765.

GitHub Actions automatically runs Python, Node, and headless Chrome checks
on pushes to the Beat Bear feature branch. The workflow file is
`.github/workflows/beat-bear-validation.yml`.
