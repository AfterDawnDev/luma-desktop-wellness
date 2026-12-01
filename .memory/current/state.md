# Current State

- Status: in_progress
- Started: 2026-12-01
- Task: Phase 4 — Activity reminders (done) and habit statistics (next).
- Baseline: `510e61a`; Batch A is implemented and verified, awaiting its Git checkpoint.
- Batch A shipped: `ActivityPolicy` (default 50 minutes, enabled), `Kind.ACTIVITY` in the shared scheduler and merge window, rotating stand-up/stretch prompt in the single popup, Activity settings page, today's activity count in the overview and tray summary. No database migration was needed.
- Product scope and open points: `.memory/project/requirements.md`. Completion rate uses responded prompts (complete + skip + snooze) as its denominator, confirmed by the user on 2026-12-01.
- Environment: confined shell can read the repository; writes inside subdirectories and Git index writes need full access.
