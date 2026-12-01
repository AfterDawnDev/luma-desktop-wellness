# Handoff

Phase 4 Batches A (Activity) and B (Insights) are implemented and verified; 48 offscreen tests pass. Next is Batch C: optional start on login and interface refinement.

## Where Insights lives

- `storage/history.py` exposes `DailyTotals` (completed/responded per kind, `completion_rate` property) and `ReminderHistory.daily_totals(first_day, last_day)`, which groups the existing `reminder_events` table by day, kind and action. No schema change.
- `ui/insights_page.py` renders a two-line summary, the seven-day `QTableWidget` and a note explaining the denominator. It takes `read_days` and `water_goal` callables so it stays independent of the database.
- `ReminderRuntime.weekly_totals(days)` returns seven entries oldest first with empty days filled in. `ReminderRuntime.history_changed` is called after every recorded answer; `core/application.py` points it at `insights.refresh`.

## Next: Batch C

Start on login belongs behind a Windows adapter: the requirement is a user-controlled toggle that does not disturb the existing start-in-tray setting or the single-instance lifecycle. Interface work should keep the agreed sidebar order (Overview, Display, Break, Hydration, Activity, Insights, Settings) and the brand palette in `.memory/project/requirements.md`.

## Constraints

- Do not exceed 100 lines of code in one change without confirming the scope first.
- Default to `QT_QPA_PLATFORM=offscreen` and temporary data for tests; never take over the user's desktop.
- Read `.memory/project/requirements.md` for delivery scope and `.memory/project/rules.md` for collaboration rules.
