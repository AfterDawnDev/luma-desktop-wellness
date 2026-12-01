# Handoff

Phase 3 is complete. Use the existing Qt virtual environment. Test offscreen with temporary data, fake clocks and fake displays.

The shared scheduler, reminder popup and SQLite completion history are integrated into the normal application entry point. Display includes opt-in per-run Gamma, offline sunrise/sunset and a separate software dimmer. The Windows backend blocks writes on unknown/HDR/shared targets. Manual recovery retains unresolved entries.

Before replacing this snapshot, archive it under `.memory/archive/2026-11-30-luma-core/`. Phase 4 adds activity reminders, Insights, startup controls and UI polish. Physical display acceptance and packaging belong to Phase 5. Review `docs/ARCHITECTURE.md` and `docs/TEST_REPORT.md`.

Environment note (2026-12-01): the workspace ACL that made every confined shell command fail was repaired; recovery records are in `D:\AgentDevRoot\luma-acl-recovery`. The test suite still needs full access because `tempfile` creates `0o700` directories that the confined identity cannot write into. Do not read the resulting `WinError 5` as a code regression.
