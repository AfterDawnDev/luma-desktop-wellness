# Handoff

Phase 4 is complete: Activity, Insights, start on login and the interface pass are implemented; 57 offscreen tests pass. Phase 5 (isolated-Windows acceptance and packaging) is next.

## Phase 4 map

- `reminders/policy.py`: `BreakPolicy`, `HydrationPolicy`, `ActivityPolicy` (50 minutes, enabled by default).
- `reminders/scheduler.py`: one state machine for four kinds. `Kind.ACTIVITY` has no rest timer; only `LONG_BREAK` and `SHORT_BREAK` start one. Adding a kind needs `Kind`, `_interval`, the `tick` advance, `Snapshot`, `can_resolve` and `configure`.
- `storage/history.py`: `reminder_events` plus `DailyTotals` and `daily_totals()`. No migration was needed for Activity.
- `ui/insights_page.py`: today's totals, the agreed completion rate, seven-day table, empty state.
- `ui/overview_page.py`: five labelled rows and the colour/pause toggles; `ReminderRuntime.refresh()` fills them through `present()`.
- `platform/windows_startup.py`: per-user Run entry with an injectable registry; `Settings.start_on_login` is the intent.
- `ui/theme.py`: brand palette applied once by `apply_theme(app)`; checkbox ticks come from `ui/assets/check.svg` (absolute path in the stylesheet, shipped via `package-data`).
- `ui/display_page.py`: four horizontal sliders (manual kelvin, warm limit, cool limit, dimming) with live value labels. `changed` fires on every edit, `set_dirty()` gates Save/Cancel, `load()` fills widgets without emitting, `set_editable(False)` keeps the actions off when the config is not writable.
- `core/display_runtime.py`: `saved` is the persisted baseline, `preferences` is what is applied. `preview()` applies instantly and switches colour temperature on, `commit()` moves the baseline, `cancel_preview()` restores the baseline and turns colour temperature back off if it was off before the preview.
- `ui/page.py`: `Page` shell (heading, description, body) and `card()` (white surface, optional `max_width`). `MainWindow.add_section(name, page, description, fill=...)` wraps pages; `fill=True` only for Display and Insights.

Layout rules that matter: the heading block lives in its own `Maximum`-policy widget, content is added with `AlignTop`, and a trailing `addStretch()` absorbs slack. Never give a card a `Maximum` vertical policy — a layout derives its maximum from its children and the slack turns into gaps between items.

## Next: Phase 5

Ask the user which isolated Windows environment to use and where packaging output should go under `D:\AgentDevRoot` before installing any tool. Acceptance covers Windows 10/11, multi-monitor, hot-plug, HDR, sleep/resume, Do Not Disturb, Gamma recovery, reminder collisions and long sessions.

## Constraints

- Do not exceed 100 lines of code in one change without confirming the scope first.
- Default to `QT_QPA_PLATFORM=offscreen`, temporary data and fake displays; never take over the user's desktop.
- Offscreen rendering needs `QFontDatabase.addApplicationFont(r"C:\Windows\Fonts\msyh.ttc")` or the screenshot is all boxes.
- Read `.memory/project/requirements.md` for delivery scope and `.memory/project/rules.md` for collaboration rules.
