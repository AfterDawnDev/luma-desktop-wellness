# Handoff

Phase 4 Batches A (Activity), B (Insights) and C1 (start on login) are implemented and verified; 54 offscreen tests pass. Remaining: Batch C2, interface refinement.

## Where start-on-login lives

- `platform/windows_startup.py`: `StartupEntry(registry, command, key, name)` with `supported`, `is_enabled`, `is_current`, `set_enabled`. `WinRegistry` imports `winreg` inside its methods so other platforms still import the module. `startup_command()` returns the packaged path when frozen, otherwise `pythonw.exe -m luma_desktop`.
- `storage/settings.py`: `Settings.start_on_login` is validated on read and save, defaults to off, and old config files without the key keep working.
- `core/application.py`: reconciles the entry at startup (rewrites a stale path), reverts both the registry entry and the checkbox when the write is denied or the config cannot be saved, and disables the checkbox on non-Windows platforms.
- Tests inject `FakeRegistry`; the suite never creates a real Run entry.

## Next: Batch C2

Interface refinement only: the agreed sidebar order (Overview, Display, Break, Hydration, Activity, Insights, Settings) and the palette in `.memory/project/requirements.md`. Audit the current Overview page before changing it; the requirement asks it to show the current colour temperature, the next break and water, today's completions and a quick toggle. Scope it before editing.

## Constraints

- Do not exceed 100 lines of code in one change without confirming the scope first.
- Default to `QT_QPA_PLATFORM=offscreen` and temporary data for tests; never take over the user's desktop.
- Read `.memory/project/requirements.md` for delivery scope and `.memory/project/rules.md` for collaboration rules.
