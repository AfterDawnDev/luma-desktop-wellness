# Handoff

Phase 4 Batches A (Activity), B (Insights) and C1 (start on login) are implemented and verified; 54 offscreen tests pass. Remaining: Batch C2, interface refinement.

## Where start-on-login lives

- `platform/windows_startup.py`: `StartupEntry(registry, command, key, name)` with `supported`, `is_enabled`, `is_current`, `set_enabled`. `WinRegistry` imports `winreg` inside its methods so other platforms still import the module. `startup_command()` returns the packaged path when frozen, otherwise `pythonw.exe -m luma_desktop`.
- `storage/settings.py`: `Settings.start_on_login` is validated on read and save, defaults to off, and old config files without the key keep working.
- `core/application.py`: reconciles the entry at startup (rewrites a stale path), reverts both the registry entry and the checkbox when the write is denied or the config cannot be saved, and disables the checkbox on non-Windows platforms.
- Tests inject `FakeRegistry`; the suite never creates a real Run entry.

## Interface state

`ui/theme.py` holds the palette and one stylesheet, applied by `apply_theme(app)` at startup. The window now opens at 620×520; the sidebar hides its scrollbar; the Insights table uses stretched header sections and 22 px rows so all seven days fit.

Preview without touching the desktop: set `QT_QPA_PLATFORM=offscreen`, load a CJK font with `QFontDatabase.addApplicationFont(r"C:\Windows\Fonts\msyh.ttc")`, then `window.grab().save(path)`. Without the font the render is all tofu boxes.

## Next: Batch C2b

The Overview page is still one `QLabel` filled with `\n\n`-separated text by `ReminderRuntime.refresh()` and `DisplayRuntime`. The requirement asks for the current colour temperature, the next break and water, today's completions and a quick toggle, so the next step is a small structured widget (label rows driven by signals) instead of one text blob. `test_reminder_runtime` asserts on `window.headline.text()`, so that test changes with the widget. Scope it before editing.

## Constraints

- Do not exceed 100 lines of code in one change without confirming the scope first.
- Default to `QT_QPA_PLATFORM=offscreen` and temporary data for tests; never take over the user's desktop.
- Read `.memory/project/requirements.md` for delivery scope and `.memory/project/rules.md` for collaboration rules.
