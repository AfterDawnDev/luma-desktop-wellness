# Agent Instructions

This repository uses the Coding Harness Memory Protocol.

## Memory Location

Memory lives in `.memory/`.

Memory is for coding agents. It is not a chat log, user-facing knowledge base, database, vector store, RAG system, automatic summarizer, or runtime.

Memory has three mandatory agent-facing jobs:

- Progress tracking
- History traceback
- Cross-session handoff

## Memory-Tracked Tasks

A Memory-tracked task is any task that:

- Changes repository files
- Requires a plan, todo list, or checklist
- Involves debugging, architecture, tests, release, migration, or refactor work
- May span multiple turns, sessions, or agents
- Produces decisions, lessons, pitfalls, patterns, or handoff value

Memory update is not required for pure Q&A with no repository changes, quick read-only lookup, one-off command output, or clarification-only conversation.

## Before Memory-Tracked Tasks

Read these files first:

```text
.memory/MEMORY.md
.memory/current/state.md
.memory/current/plan.md
.memory/current/todo.md
.memory/current/handoff.md
```

Then read only the additional Memory files needed for the task:

```text
.memory/project/*
.memory/lessons/*
.memory/decisions/*
```

Do not load the entire `.memory/` tree by default.

If `.memory/current/state.md` shows a completed task and you need to replace `current/*`, first archive the existing current snapshot under `.memory/archive/YYYY-MM-DD-task-slug/`.

## Mandatory Progress Tracking

For every Memory-tracked task, update current task files as work starts, changes, verifies, and completes:

```text
.memory/current/state.md
.memory/current/plan.md
.memory/current/todo.md
.memory/current/verify.md
.memory/current/handoff.md
```

At task start, update `state.md`, `plan.md`, and `todo.md`.

When the plan changes, update `plan.md` and `todo.md`.

When verification is run or intentionally skipped, update `verify.md`.

At task completion, update `state.md`, `todo.md`, `verify.md`, and `handoff.md`.

Do not complete a Memory-tracked task without a handoff.

## History Traceback

Before replacing completed `current/*` files, archive the completed snapshot to:

```text
.memory/archive/YYYY-MM-DD-task-slug/
```

The archive snapshot must include `state.md`, `plan.md`, `todo.md`, `verify.md`, and `handoff.md`.

Add stable project facts, rules, architecture notes, ADRs, bug lessons, pitfalls, or patterns only when they are verified, reusable, maintainable, and project-related.

Use `.memory/inbox/pending.md` for uncertain candidates.

Use `.memory/inbox/rejected.md` for rejected items when recording the rejection is useful.

## Safety

Never record chain of thought, secrets, tokens, passwords, API keys, raw logs, or conversation transcripts in Memory.

When Memory conflicts with source code, user instructions, or ADRs, follow the conflict priority in `.memory/MEMORY.md` and update stale Memory.
