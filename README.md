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

- Choose a speed from 40 to 200 BPM.
- Choose a time signature from `2/4` to `16/4`.
- Tap each circle to cycle **off → normal beat → accent → off**.
- Press Play to hear and see the pattern.

All application source code is under `src/`. The app is implemented primarily with Python and NiceGUI. The small `src/rhythm_toy/audio.js` file schedules audio in the browser so the beat remains steady. Reusable rhythm logic and theme constants are in `src/shared/`.

## Test

```bash
uv run pytest
```
