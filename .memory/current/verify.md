# Verification

- Batch A (`2026-12-01`): 44 offscreen tests, `OK`.
- Batch B (`2026-12-01`): 48 offscreen tests, `OK`.
- Batch C1 (`2026-12-01`): 54 offscreen tests, `OK`, exit code 0. Six new tests cover enabling, disabling, absent-entry no-op, stale-path rewrite, denied write, the unfrozen command, the `start_on_login` round trip, and an invalid value being rejected while the file is preserved.
- Batch C1 registry tests use an in-memory fake, so no real start-on-login entry is created or removed by the suite.
- `python -B -m unittest discover` with `QT_QPA_PLATFORM=offscreen` from the repository root.
- Not covered yet: interface refinement (Batch C2); the real start-on-login entry is not exercised against HKCU in tests.
- Pending for release: real Windows display, HDR, hot-plug, native notification and long-session acceptance.
