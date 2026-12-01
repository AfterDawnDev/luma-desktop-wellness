# Handoff

Phase 4 Batch A (Activity) is implemented and verified; 44 offscreen tests pass. Next is Batch B, Insights.

## How Activity is wired

- `reminders/policy.py` holds `ActivityPolicy` (default 50 minutes, enabled). `storage/preferences.py` exposes `activity_enabled` and `activity_minutes` and returns three policies.
- `reminders/scheduler.py` owns `Kind.ACTIVITY`: `_interval`, `tick`, `snapshot().seconds_to_activity`, `can_resolve`, `start_rest` and `configure` all treat it as a prompt without a rest timer. Only `LONG_BREAK` and `SHORT_BREAK` start a rest.
- `ui/reminder_popup.py` rotates the two prompts in `ACTIVITY_PROMPTS`; `ui/reminder_settings.py` builds pages from `NUMBER_FIELDS` and `TIME_FIELDS`, so another kind needs one table entry and one section line in `core/application.py`.
- History already stores `kind` as text, so new kinds need no schema migration.

## Next: Batch B (Insights)

Read `storage/history.py` (`reminder_events` with `kind`, `action`, `recorded_at`, `local_day`). Today and last-seven-day counts, completion rate over responded prompts, empty state, and wording that explains the denominator. No health scoring or medical framing.

## Constraints

- Do not exceed 100 lines of code in one change without confirming the scope first.
- Default to `QT_QPA_PLATFORM=offscreen` and temporary data; never take over the user's desktop.
- Confined shell writes inside subdirectories and Git index writes need full access. Do not re-fix permissions; see `.memory/lessons/pitfalls.md`.
- Read `.memory/project/requirements.md` for delivery scope and `.memory/project/rules.md` for collaboration rules.
