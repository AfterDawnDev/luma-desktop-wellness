# Current State

- Status: in_progress
- Started: 2026-12-01
- Task: Phase 4 — Activity, Insights and start-on-login are implemented; interface refinement remains.
- Baseline: `b8aac3e` holds Batches A and B. Batch C1 (start on login) is implemented and verified, awaiting its Git checkpoint.
- Batch C1 shipped: `platform/windows_startup.py` (per-user Run entry, injectable registry, source vs packaged command), `start_on_login` in `config.json` with validation, a Settings checkbox, startup reconciliation of a stale path, and an OSError rollback that restores both the entry and the checkbox.
- Remaining in Phase 4: interface refinement (C2), to be scoped separately.
- Environment: the session runs with full access, so tests and Git write directly.
