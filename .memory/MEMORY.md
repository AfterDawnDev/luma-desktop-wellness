# Coding Harness Memory Protocol

Memory is a file-based long-term context protocol for coding agents such as Codex and Claude Code.

Memory is not a user-facing product feature, knowledge base, chat log, RAG system, database, or agent runtime.

The primary consumer is an agent. Human readability exists to make review and maintenance possible.

## Core Principle

Record only information that is likely to remain useful in a future session, task, or context window.

Do not record conversation transcripts, raw logs, secrets, or chain of thought.

Memory has two critical jobs for coding agents:

- Progress tracking: preserve the current task state, plan, todo list, verification status, and handoff.
- History traceback: preserve completed task snapshots so future agents can reconstruct what happened and why.

## Memory-Tracked Task Definition

A Memory-tracked task is any task that:

- Changes repository files
- Requires a plan, todo list, or checklist
- Involves debugging, architecture, tests, release, migration, or refactor work
- May span multiple turns, sessions, or agents
- Produces decisions, lessons, pitfalls, patterns, or handoff value

Memory update is not required for:

- Pure Q&A with no repository changes
- Quick read-only lookup
- One-off command output
- Clarification-only conversation

## Directory Contract

```text
.memory/
├── MEMORY.md
├── project/
│   ├── facts.md
│   ├── rules.md
│   ├── architecture.md
│   ├── commands.md
│   └── glossary.md
├── decisions/
│   ├── ADR-0001-memory-as-files.md
│   └── ADR-0002-xxx.md
├── lessons/
│   ├── bugs.md
│   ├── pitfalls.md
│   └── patterns.md
├── current/
│   ├── state.md
│   ├── plan.md
│   ├── todo.md
│   ├── verify.md
│   └── handoff.md
├── inbox/
│   ├── pending.md
│   └── rejected.md
└── archive/
```

Do not rename or repurpose these paths.

## Agent Read Protocol

Before any Memory-tracked task, read these files first:

```text
.memory/MEMORY.md
.memory/current/state.md
.memory/current/plan.md
.memory/current/todo.md
.memory/current/handoff.md
```

Then read only the additional files needed for the task:

```text
.memory/project/*
.memory/lessons/*
.memory/decisions/*
```

Do not load the entire Memory tree by default.

## Agent Write Protocol

Agents may update Memory without user approval when the update is stable, project-relevant, and useful for future work.

For Memory-tracked tasks, progress tracking is mandatory. Do not skip `current/*` updates merely because the task feels small after work begins.

Use these destinations:

- Project facts: `.memory/project/facts.md`
- Long-term rules: `.memory/project/rules.md`
- Architecture facts: `.memory/project/architecture.md`
- Commands and workflows: `.memory/project/commands.md`
- Domain vocabulary: `.memory/project/glossary.md`
- Architecture decisions: `.memory/decisions/ADR-xxxx-title.md`
- Reusable bug lessons: `.memory/lessons/bugs.md`
- Reusable pitfalls: `.memory/lessons/pitfalls.md`
- Reusable patterns: `.memory/lessons/patterns.md`
- Current task state: `.memory/current/state.md`
- Current task plan: `.memory/current/plan.md`
- Current task todo list: `.memory/current/todo.md`
- Verification status: `.memory/current/verify.md`
- Agent handoff: `.memory/current/handoff.md`

If uncertain whether something belongs in formal Memory, write it to `.memory/inbox/pending.md`.

If something must not enter formal Memory, record the rejection and reason in `.memory/inbox/rejected.md` when useful.

## Mandatory Progress Tracking Protocol

For every Memory-tracked task:

- At task start, update `.memory/current/state.md`, `.memory/current/plan.md`, and `.memory/current/todo.md`.
- When the plan changes, update `.memory/current/plan.md` and `.memory/current/todo.md`.
- When meaningful progress is made, update `.memory/current/state.md` or `.memory/current/todo.md`.
- When verification is run or intentionally skipped, update `.memory/current/verify.md`.
- When a phase or task completes, update `.memory/current/handoff.md`.
- At task completion, ensure `state.md`, `plan.md`, `todo.md`, `verify.md`, and `handoff.md` describe the final task outcome.

Current files must stay concise. They are task state, not a transcript.

## Mandatory History Traceback Protocol

Before replacing a completed `.memory/current/*` snapshot with a new Memory-tracked task, archive the completed snapshot.

Archive path format:

```text
.memory/archive/YYYY-MM-DD-task-slug/
```

Each archive snapshot must include at least:

```text
state.md
plan.md
todo.md
verify.md
handoff.md
```

Archive snapshots are for historical traceback. Do not store raw logs, secrets, conversation transcripts, or chain of thought in archive files.

## Reflection Entries

When a user points out that an agent designed or implemented a feature poorly, record a reflection only if it produces a reusable lesson.

Place the reflection in the matching lessons file:

- Confirmed defect or regression: `.memory/lessons/bugs.md`
- Bad assumption, missed constraint, or weak design judgment: `.memory/lessons/pitfalls.md`
- Better repeatable approach discovered afterward: `.memory/lessons/patterns.md`

A reflection should capture:

- What was missed
- Why the design was insufficient, stated as an observable cause
- What signal should have been checked earlier
- What future agents should do differently

Do not record chain of thought, blame, apology text, conversation transcripts, or speculative psychology.

## Quality Rules

Each Memory entry must be:

- Verifiable
- Reusable
- Maintainable
- Related to this project

Do not store:

- Temporary speculation
- Unverified conclusions
- Conversation content
- Large logs
- Tokens
- Secrets
- Passwords
- API keys
- Chain of thought

## Conflict Rules

When sources conflict, use this priority:

```text
User Instruction
>
Repository Source Code
>
ADR
>
Project Facts
>
Lessons
>
Current State
```

If old Memory conflicts with source code, treat source code as authoritative and update Memory.

## Entry Format

Prefer compact entries with enough context to be useful:

```text
## YYYY-MM-DD - Short Title

- Status: active | superseded | archived
- Source: file path, command, ADR, or user instruction
- Memory: Stable fact, rule, lesson, or task state.
- Reuse: When a future agent should apply this.
```

Keep entries concise. Link to files instead of copying long content.
