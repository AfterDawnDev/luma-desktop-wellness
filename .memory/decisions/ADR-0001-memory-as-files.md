# ADR-0001: Memory As Files

- Status: accepted
- Date: 2026-06-11

## Context

Coding agents need durable project context across sessions, tasks, and context windows.

The Memory module must be readable, Git friendly, agent friendly, and self-contained inside the project.

It must not become a database, vector store, RAG system, chat log, automatic summarizer, or agent runtime.

## Decision

Store Memory as Markdown files under `.memory/` using the fixed directory contract defined in `.memory/MEMORY.md`.

Agents read the root protocol and selected current files before non-trivial work. Agents update Memory files when they discover stable, reusable, project-relevant information.

## Consequences

- Memory can be reviewed with normal file and Git workflows.
- Agents can read only the files needed for a task.
- The protocol remains portable and does not require services or indexing.
- Quality depends on agents keeping entries concise, verified, and maintained.
