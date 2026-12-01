# Verification

- Batch A: 44 offscreen tests, `OK`. Batch B: 48. Batch C1: 54. Interface rework: 57.
- Display sliders (`2026-12-02`): 66 offscreen tests, `OK`, exit code 0. Nine new tests cover slider loading without marking the page dirty, dirty tracking and the `changed` signal, label formatting, load resetting an edit, invalid coordinates, the read-only state, and three runtime flows: preview applying `warmer()` immediately and checking the toggle, cancel restoring the original ramp and unchecking, and commit moving the baseline while keeping the preview.
- Visual review: rendered the Display page and its dirty state offscreen; sliders, value labels and the enabled Save/Cancel pair confirmed.
- `python -B -m unittest discover` with `QT_QPA_PLATFORM=offscreen` from the repository root.
- Not covered: a real monitor reacting to preview, HDR, hot-plug, native notifications, and a real start-on-login entry. Phase 5 acceptance is the next gate.
