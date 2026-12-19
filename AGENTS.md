# Project guidance

## Environment and commands

- Use `uv` to manage dependencies and run Python; do not introduce another package manager or depend on a global Python environment.
- Install the locked development environment with `uv sync --locked --group dev`.
- Start Rhythm Toy with `uv run python -m rhythm_toy.app`.
- Run the test suite with `uv run pytest`. Add focused tests when changing behavior, and run the relevant checks before reporting completion.
- Check browser logic with `node tests/test_keyboard.mjs` and `node tests/test_audio.cjs`. For real Chrome interactions, mobile layout, and offline audio rendering, use `uv run python tests/browser_smoke.py` with an isolated headless Chrome on debugging port 9223 (see that script's instructions).
- Keep `pyproject.toml` and `uv.lock` consistent when changing dependencies. Do not commit `.venv` or cache files.

## Code layout

- `src/rhythm_toy/app.py` owns the NiceGUI page and Python interaction state.
- `src/rhythm_toy/audio.js` owns browser audio and beat scheduling. Keep sounds and visual beat progression synchronized; stop active playback cleanly.
- `src/rhythm_toy/styles.css` owns the page styling. Reuse the existing visual language and shared theme constants where useful.
- `src/shared/rhythm.py` contains reusable, UI-independent rhythm logic; its tests live in `tests/`.
- `.vscode/` provides uv-backed Run and Debug configurations. Preserve the `Run Rhythm Toy` and `Test Rhythm Toy` workflows and dependency-sync task.

## Child-friendly interaction

- Design for toddlers: large click and touch targets, readable rounded typography, simple labels, and clear feedback.
- Distinguish beat states with icons or labels as well as color. Keep the active beat and progression direction easy to identify.
- Keep sound levels audible and consistent without clipping. Preserve a clear difference between normal and accented beats and keep off beats silent.
- Show keyboard shortcuts in the UI and avoid intercepting normal typing or native controls while they have focus.
- Check changed interactions, narrow-screen layout, and browser audio behavior when tools permit. State explicitly which runtime or listening checks could not be performed.

## Working conventions

- Follow the user's requested scope. When the user requests parallel agents, assign bounded tasks and review the combined result before marking the work complete.
- Keep documentation aligned with the actual run commands and behavior.
- After every user-visible UI change, refresh the desktop reference screenshot at `ui-reference/rhythm-toy-desktop.png` using a deterministic browser viewport; review the image and document any capture limitations.
- Do not commit or push unless the user requests it. Report changes, checks run, and any remaining limitations clearly.
