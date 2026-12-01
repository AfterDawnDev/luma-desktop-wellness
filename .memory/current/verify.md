# Verification

- Batch A (`2026-12-01`): 44 offscreen tests, `OK`.
- Batch B (`2026-12-01`): 48 offscreen tests, `OK`, exit code 0. Four new tests cover daily aggregation of completed and responded counts, the completion-rate denominator, excluding days outside the range, the seven-row table with 今天/昨天 labels, the rate column, the empty state, and the water goal in the today summary.
- `python -B -m unittest discover` with `QT_QPA_PLATFORM=offscreen` from the repository root; the session now runs with full access, so no temporary-directory workaround is needed.
- Not covered yet: start on login and interface refinement (Batch C).
- Pending for release: real Windows display, HDR, hot-plug, native notification and long-session acceptance.
