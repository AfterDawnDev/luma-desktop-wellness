# Verification

- Batch A: 44 offscreen tests, `OK`. Batch B: 48, `OK`. Batch C1: 54, `OK`. C2a/C2b: 57, `OK`.
- Interface rework (`2026-12-01`): 57 offscreen tests, `OK`, exit code 0. No test asserts on the window size or the layout internals, so the rework needed no test changes.
- Visual review: rendered every page and the reminder popup at 900×640 offscreen with the Microsoft YaHei font loaded; previews in `D:\AgentDevRoot\luma-ui-previews\`. Fixed after review: the settings card stretching to the full page and scattering its checkboxes, the Display action buttons falling below the fold, the Insights table clipping rows, and time-edit spin-button artifacts.
- `python -B -m unittest discover` with `QT_QPA_PLATFORM=offscreen` from the repository root.
- Not covered: real Windows rendering, native notifications, HDR, hot-plug, and a real start-on-login entry. Phase 5 acceptance is the next gate.
