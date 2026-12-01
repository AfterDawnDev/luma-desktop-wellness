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

## 2026-12-02 - Interface Shell And Display Preview Model

- Status: active
- Source: `ui/theme.py`, `ui/page.py`, `ui/window.py`, `ui/display_page.py`, `core/display_runtime.py`.
- Architecture: The window is 900×640 with a compact header, a 156 px sidebar and a footer status line. Every section is wrapped by `ui/page.py`'s `Page` (heading plus one-line description); `MainWindow.add_section(name, page, description, fill=)` decides whether the body fills the height. Visual tokens and the whole stylesheet live in `ui/theme.py`; the checkbox tick is `ui/assets/check.svg`, shipped through `package-data`.
- Architecture: The Display page edits with sliders and previews live. `DisplayRuntime.saved` is the persisted baseline while `preferences` is what is currently applied; `preview()` changes only the latter and switches colour temperature on, `commit()` moves the baseline, `cancel_preview()` restores it and turns colour temperature back off when it was off before the preview.
- Reuse: Keep new settings pages on the `Page` + `card()` shell, keep preview-then-save semantics for anything that touches the display, and never give a card a `Maximum` vertical size policy.

