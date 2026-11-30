# Handoff

Compact handoff for the next agent.

## Current Task

Strengthen Memory progress tracking and history traceback guidance.

## Status

Completed.

## What Changed

- Archived the previous completed current snapshot to `.memory/archive/2026-06-11-memory-protocol-bootstrap/`.
- Added Memory-tracked task definition to `.memory/MEMORY.md`.
- Added mandatory progress tracking and history traceback protocols.
- Updated `AGENTS.md` and `CLAUDE.md` with matching mandatory guidance.
- Updated `.memory/project/rules.md` with long-term Memory tracking rules.

## Next Steps

- Future agents must use "Memory-tracked task" rules instead of subjective "non-trivial task" judgment.
- Before replacing completed `current/*`, archive the completed snapshot under `.memory/archive/YYYY-MM-DD-task-slug/`.
- Keep `AGENTS.md` and `CLAUDE.md` identical when changing agent-facing Memory guidance.

## Cautions

- Do not add database, vector search, RAG, CLI, summarizer, or runtime behavior for this task.
- Do not record chain of thought in Memory.
- Do not add `lessons/reflections.md` unless the strict Memory layout is intentionally revised by a future user instruction or ADR.
