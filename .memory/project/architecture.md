# Architecture

Stable architecture facts and boundaries.

## Entries

<!--
## YYYY-MM-DD - Short Title

- Status: active
- Source: ADR, code path, or user instruction
- Architecture: The confirmed architecture fact.
- Reuse: How future agents should use this information.
-->

## 2026-06-11 - Memory Is Project-Local Files

- Status: active
- Source: `.memory/decisions/ADR-0001-memory-as-files.md`
- Architecture: Memory is stored as Markdown files under `.memory/` inside the project repository.
- Reuse: Keep Memory self-contained, readable, and Git friendly.

## 2026-12-01 - Luma Runtime Entry Points

- Status: active
- Source: application code at `bcfde56` and `docs/ARCHITECTURE.md`.
- Architecture: `core/application.py` wires the Qt window, tray, configuration and services. Reminder rules in `reminders/policy.py` feed `reminders/scheduler.py`. `core/reminder_runtime.py` drives the single timer, grouped popup and history. `storage/history.py` and `storage/preferences.py` are the starting points for statistics and Activity persistence.
- Architecture: `platform/windows_attention.py` and `windows_events.py` provide Windows signals. `core/display_runtime.py`, `display/gamma.py` and `platform/windows_display.py` handle serialized display changes. Qt owns the independent software-dimming overlay.
- Reuse: Add new reminder kinds to the existing scheduler and UI flow. Keep Windows startup integration behind an adapter. Preserve the display backup/readback protections and the no-desktop testing rule.
