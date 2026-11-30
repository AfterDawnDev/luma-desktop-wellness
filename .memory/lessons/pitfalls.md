# Pitfalls

Reusable warnings about mistakes that are easy to repeat.

## Entries

<!--
## YYYY-MM-DD - Short Title

- Status: active
- Pitfall: The mistake or misleading assumption.
- Impact: What can go wrong.
- Avoidance: What future agents should do instead.
- Reflection: Why the original design or implementation judgment was insufficient, stated as a reusable lesson.
- Source: File, command, ADR, or user instruction.
-->

## 2026-06-11 - Do Not Treat Memory As RAG

- Status: active
- Pitfall: Expanding Memory into retrieval, embeddings, chat history, or automatic summarization violates the module boundary.
- Impact: Adds runtime complexity and changes the protocol from file-based agent context into a product subsystem.
- Avoidance: Keep Memory changes limited to protocol documentation, templates, and agent contracts unless a later ADR explicitly changes scope.
- Reflection: Scope constraints should be treated as architecture boundaries before adding mechanisms.
- Source: user task "Deliverables" and "Core Principle"
