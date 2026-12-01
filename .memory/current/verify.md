# Verification

- Batch A (`2026-12-01`): 44 offscreen tests, `OK`.
- Batch B (`2026-12-01`): 48 offscreen tests, `OK`.
- Batch C1 (`2026-12-01`): 54 offscreen tests, `OK`.
- C2a (`2026-12-01`): 54 offscreen tests, `OK`, exit code 0. The change is visual only; no test assertions depend on the window size, the sidebar scrollbar or the table sizing.
- Visual check: rendered `MainWindow` offscreen at 620×520 with a system CJK font loaded and inspected the PNGs in `D:\AgentDevRoot\luma-ui-previews\`. The sidebar scrollbar, the clipped completion-rate column and the four-of-seven visible rows were all confirmed fixed. Offscreen rendering needs `QFontDatabase.addApplicationFont` or the text renders as boxes.
- Pending: C2b Overview restructure; real Windows display, HDR, hot-plug, native notification and long-session acceptance.
