# Commands

Project commands that future agents can reuse.

## Entries

<!--
## YYYY-MM-DD - Short Title

- Status: active
- Command: `command here`
- Purpose: What this command verifies or performs.
- Notes: Preconditions or expected output.
-->

## 2026-06-11 - Inspect Memory Files

- Status: active
- Command: `find .memory -maxdepth 3 -type f | sort`
- Purpose: Verify the Memory file layout.
- Notes: Use before or after Memory updates to confirm expected paths exist.

## 2026-12-01 - Run The Luma Test Suite

- Status: active
- Command: `$env:PYTHONPATH = 'D:\AgentDevRoot\Luma\src'; $env:QT_QPA_PLATFORM = 'offscreen'; .\.venv\Scripts\python.exe -B -m unittest discover` from the repository root.
- Purpose: Run all 38 regression tests with a headless Qt backend.
- Notes: Requires full access in DSH. The suite builds its temporary roots with `tempfile`, whose `0o700` directories are not writable by the confined command identity, producing `WinError 5` failures that do not indicate a code defect. See `.memory/lessons/pitfalls.md`.
