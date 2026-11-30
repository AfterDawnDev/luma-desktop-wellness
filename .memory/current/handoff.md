# Handoff

Phase 2 is complete. Luma launches from the source tree using PySide6 Essentials. Startup, shutdown, tray behavior, single-instance activation, versioned settings and local logs are in place.

Run and test commands are in `README.md`. All eight regression tests passed. Keep the user's active desktop free during future testing and use Qt offscreen tests or ask before using the desktop. Isolate settings and logs in test fixtures.

Before replacing this snapshot, archive it under `.memory/archive/2026-11-30-luma-foundation/`. Phase 3 covers the display backend, break and hydration reminders, and a shared scheduler. Follow the user's change-size and installation confirmation rules.
