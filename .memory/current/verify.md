# Verification

- Phase 2 baseline: eight tests passed at `ce5b5c3`.
- Microsoft documents that Gamma writes can report success without changing the display and that results are undefined with HDR. A production backend must read back changes before reporting success.
- `python -B -m unittest tests.test_reminder_policy -v` passed five tests with `PYTHONPATH=src`; no windows or display operations were used.
- Full `python -B -m unittest discover` in Qt offscreen mode passed all 38 tests, including merged popup and history integration, two-process single-instance and fake display recovery. Windows display structure sizes matched the expected SDK layout.
- Strict UTF-8 without BOM and `pip check` passed.
- Hardware color and native desktop acceptance remain for Phase 5. See `docs/TEST_REPORT.md`.
