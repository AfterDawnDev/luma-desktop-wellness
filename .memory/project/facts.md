# Project Facts

Stable, verified facts about this repository.

## Entries

<!--
## YYYY-MM-DD - Short Title

- Status: active
- Source: path or command that verifies the fact
- Memory: The stable project fact.
- Reuse: When future agents should rely on this fact.
-->

## 2026-06-11 - Memory Module Is File Protocol

- Status: active
- Source: user task "Implement Coding Harness Memory Protocol"
- Memory: The Memory module is a filesystem-based protocol and agent contract for long-term coding-agent context. It is not a database, vector store, RAG system, chat log, knowledge base, automatic summarizer, or runtime.
- Reuse: Keep future Memory work scoped to protocol files and templates unless a later ADR changes this.

## 2026-11-30 - Luma Product Identity And Paths

- Status: active
- Source: user-provided Luma development specification.
- Memory: The product is Luma Desktop Wellness, package `luma_desktop`, application ID `com.luma.desktop`, executable `Luma.exe`, configuration under `%APPDATA%\Luma`, and data/logs/database under `%LOCALAPPDATA%\Luma`.
- Reuse: Apply to source names, UI, packaging, storage, logs, and release artifacts.

## 2026-11-30 - Reviewed Upstream Revisions

- Status: active
- Source: `docs/TECHNICAL_RESEARCH.md` and local inspection of upstream `main` branches.
- Memory: Research inspected OpenCareEyes `5a6f0e5` (Apache-2.0), WarmDimmer `9827fde` (MIT), and Pausetta `57568a1` (GPL-3.0-only) on 2026-11-30.
- Reuse: Pin technical and licensing claims to these revisions until a future research refresh.
