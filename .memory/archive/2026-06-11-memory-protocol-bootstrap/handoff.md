# Handoff

Compact handoff for the next agent.

## Current Task

Implement Coding Harness Memory Protocol as filesystem templates and agent contracts.

## Status

Completed.

## What Changed

- Created `.memory/` directory tree.
- Added `.memory/MEMORY.md` protocol.
- Added project, decisions, lessons, current, inbox, and archive directories.
- Added templates for facts, rules, architecture, commands, glossary, ADRs, bugs, pitfalls, patterns, current state, plan, todo, verify, handoff, pending, and rejected Memory.
- Added matching `AGENTS.md` and `CLAUDE.md` contracts.
- Added reflection guidance as fields inside existing lessons templates.
- Installed the Memory Protocol into `/root/yuyun-sonnet-2.0-ds`; target `CLAUDE.md` was preserved and appended with Memory guidance, and target `AGENTS.md` was created from the merged content.

## Next Steps

- Future agents should follow `.memory/MEMORY.md` and read the required current files before non-trivial work.
- In `/root/yuyun-sonnet-2.0-ds`, future agents should also respect the existing GSD workflow guidance preserved in `AGENTS.md` and `CLAUDE.md`.

## Cautions

- Do not add database, vector search, RAG, CLI, summarizer, or runtime behavior for this task.
- Do not record chain of thought in Memory.
- Do not add `lessons/reflections.md` unless the strict Memory layout is intentionally revised by a future user instruction or ADR.
