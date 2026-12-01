# Verification

- Batch A: 44 offscreen tests, `OK`. Batch B: 48, `OK`. Batch C1: 54, `OK`. C2a: 54, `OK`.
- C2b (`2026-12-01`): 57 offscreen tests, `OK`, exit code 0. Three new tests cover the five Overview rows starting empty and updating through `present`, the colour toggle not echoing its own signal, and the pause control being reachable by the runtime. The existing runtime test now asserts the Overview rows instead of `headline.text()`.
- Visual check: rendered at 620×520 offscreen with a CJK font loaded; the home page shows five labelled rows plus the two quick toggles. Previews in `D:\AgentDevRoot\luma-ui-previews\`.
- `python -B -m unittest discover` with `QT_QPA_PLATFORM=offscreen` from the repository root.
- Not covered: real Windows rendering, native notifications, HDR, hot-plug, and a real start-on-login entry. Phase 5 acceptance is the next gate.
