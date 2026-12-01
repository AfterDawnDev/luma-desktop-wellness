# Project Rules

Long-term development rules that future agents should follow.

## Entries

<!--
## YYYY-MM-DD - Short Title

- Status: active
- Source: user instruction, ADR, or repository policy
- Rule: The rule to follow.
- Reuse: When this rule applies.
-->

## 2026-06-11 - Memory Read Before Memory-Tracked Work

- Status: active
- Source: `.memory/MEMORY.md`
- Rule: Before any Memory-tracked task, read `.memory/MEMORY.md`, `.memory/current/state.md`, `.memory/current/plan.md`, `.memory/current/todo.md`, and `.memory/current/handoff.md`.
- Reuse: Apply at the start of future coding-agent sessions in this repository.

## 2026-06-11 - No Chain Of Thought In Memory

- Status: active
- Source: user task "Rejected Memory"
- Rule: Do not record chain of thought in any Memory file.
- Reuse: Apply whenever updating `.memory/`.

## 2026-06-12 - Mandatory Progress Tracking

- Status: active
- Source: `.memory/MEMORY.md`
- Rule: Memory-tracked tasks must update `.memory/current/state.md`, `.memory/current/plan.md`, `.memory/current/todo.md`, `.memory/current/verify.md`, and `.memory/current/handoff.md` as work starts, changes, verifies, and completes.
- Reuse: Apply whenever a task changes files, needs a plan, spans turns, or produces handoff value.

## 2026-06-12 - Mandatory Completed Snapshot Archive

- Status: active
- Source: `.memory/MEMORY.md`
- Rule: Before replacing completed `.memory/current/*` files for a new Memory-tracked task, archive the completed snapshot under `.memory/archive/YYYY-MM-DD-task-slug/`.
- Reuse: Apply before starting a new tracked task when `current/state.md` shows the previous task is completed.

## 2026-11-30 - Luma Platform Boundaries

- Status: active
- Source: user-provided Luma development specification.
- Rule: Keep core, platform, display, reminders, storage, UI, and system responsibilities separated; platform APIs must be accessed through adapters rather than scattered through UI or reminder code.
- Reuse: Apply to every implementation and review phase.

## 2026-11-30 - Luma License Boundary

- Status: active
- Source: user specification and `docs/TECHNICAL_RESEARCH.md`.
- Rule: Preserve Apache/MIT notices for reused code and do not copy Pausetta GPL-3.0-only code unless the user explicitly chooses the resulting GPL obligations.
- Reuse: Apply before importing or adapting any upstream implementation.

## 2026-11-30 - Luma Display Safety

- Status: active
- Source: user-provided Luma development specification.
- Rule: Never silently modify display settings; distinguish Gamma Ramp, software dimming, and hardware brightness; capture recoverable state before applying effects and provide clear unsupported-device or recovery feedback.
- Reuse: Apply to display architecture, UI wording, tests, and release checks.

## 2026-11-30 - Desktop Testing

- Status: active
- Source: user feedback during the Phase 2 verification.
- Rule: Use headless checks with temporary settings by default. Ask before opening or controlling the user's live desktop. Use a separate desktop or VM for native visual checks if one is available and authorized.
- Reuse: Apply to testing windows, trays, reminders, display effects, and installer flows.

## 2026-12-01 - Luma Collaboration

- Status: active
- Source: current user collaboration instructions.
- Rule: Explain technical terms in plain Chinese and report progress after each main stage. Before any change exceeding 100 lines of code, summarize its scope and ask for confirmation. For meaningful architecture, data, security, cost, compatibility, maintenance or irreversible choices, explain the options and ask first.
- Rule: Use existing dependencies. Ask before adding dependencies, frameworks or tools and confirm the install destination under `D:\AgentDevRoot`. Keep text in UTF-8 without BOM.
- Rule: Audit existing UI before modifying it. Preserve the information architecture and reuse current components, then check behavior and significant layouts in an approved environment. Keep local Git checkpoints for verified work.
- Reuse: Apply to continued development in any coding agent. The user prefers clickable options when available.
