# Verification

- Batch A (`2026-12-01`): `python -B -m unittest discover` with `QT_QPA_PLATFORM=offscreen` ran 44 tests, `OK` (38 previous + 6 new). Command needs full access because the suite builds temporary directories.
- Covered by the new tests: Activity default 50 minutes and enable flag, shared merge window, immediate completion without a rest timer, disabled state hiding the countdown, interval change resetting the countdown, configuration range rejection, and the popup test that records today's activity count and persists it.
- Not covered yet: seven-day aggregates (Batch B), start on login (Batch C).
- Pending for release: real Windows display, HDR, hot-plug, native notification and long-session acceptance.
