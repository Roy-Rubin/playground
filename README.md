# Playground

Small Python experiments for app and website ideas. The first is **Rhythm Toy**, a one-page musical-beat activity for toddlers.

## Run Rhythm Toy locally

```bash
uv sync --group dev
uv run python -m rhythm_toy.app
```

Open the local address printed in the terminal.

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
