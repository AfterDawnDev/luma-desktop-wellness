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

## 2026-12-01 - Confined Test Runs Fail Inside TemporaryDirectory

- Status: active
- Pitfall: On this Windows host, Python 3.12 `os.mkdir(path, 0o700)` creates a non-inheriting explicit DACL containing only `OWNER RIGHTS`, `SYSTEM` and `Administrators`. `tempfile.TemporaryDirectory()` and `mkdtemp()` create their root with `0o700`, so a DSH-confined command identity (granted through a dedicated SID ACE on the workspace) cannot create subdirectories or files inside them. `python -m unittest discover` then reports `WinError 5` / `FileNotFoundError` in temp paths: 24 errors and 5 failures while the code is unchanged and green.
- Impact: A sandboxed run looks like a large regression even though no source file changed. Time is lost debugging Luma instead of the environment.
- Avoidance: Treat `WinError 5` inside `%TEMP%` or inside a `TemporaryDirectory` as an environment signal, not a code failure. Run the Luma suite with full access, and confirm with `git status` that the tree is clean before believing a failure means broken code.
- Reflection: Compare a confined run against an unconfined run before reading individual tracebacks; the failing operation must be reproduced in both modes before attributing it to the project.
- Source: 2026-12-01 session diagnosing `sandbox-local: windows-acl workspace grant failed` and the follow-up temp-directory denials.

## 2026-12-01 - Workspace Write Grant Needs WRITE_OWNER

- Status: active
- Pitfall: When the DSH sandbox reports `windows-acl workspace grant failed: SetNamedSecurityInfoW failed (Win32 5): grantWrite(<workspace>)`, the workspace directory is missing effective `WRITE_OWNER` for the signed-in user even when `WRITE_DAC` is present and the user owns the directory. Adding a full-control entry for the current user repairs provisioning.
- Impact: Every shell command, not only writes, fails before it runs, so git, tests and formatters are all unavailable in confined mode.
- Avoidance: Use the `diagnose-windows-sandbox-acl` skill script once with approval, `-Path` and `-AllowRoot` set to the workspace, `-Out` set to a persistent directory beside it. Do not hand-edit permissions. Recovery records for this repository live in `D:\AgentDevRoot\luma-acl-recovery`.
- Reflection: The error names the operation (`grantWrite`) but not the missing right; read the inspected ACL rather than the operation name before forming a theory.
- Source: 2026-12-01 session; repair verified `writeOwner` false to true and confirmed by a confined `git status` and workspace write.

## 2026-12-01 - PowerShell 5.1 Rewrites UTF-8 Text As Garbage

- Status: active
- Pitfall: `Get-Content`/`Set-Content` in Windows PowerShell 5.1 default to the ANSI code page. Reading a UTF-8 file that contains Chinese and writing it back corrupts the characters and can break Python string literals.
- Impact: Silent file corruption that only shows up as a `SyntaxError` or mojibake later.
- Avoidance: Edit repository text with the file tools. When a shell round trip is unavoidable, pass `-Encoding utf8` on both read and write and re-read the file to confirm. Keep the no-BOM rule in mind.
- Reflection: Treat the editor as the safe path and the shell as the risky path for every non-ASCII file.
- Source: 2026-12-01 offline screenshot helper rewrite during the Phase 4 interface work.

## 2026-12-01 - Qt Layout Slack Hides In Size Policies

- Status: active
- Pitfall: In Qt, an item whose vertical size policy is `Preferred` can absorb the leftover height of a `QVBoxLayout`, so a `QLabel` heading grows to hundreds of pixels and pushes everything apart. Giving the same layout's only child a `Maximum` policy is worse: a `QLayout` derives its maximum size from its children, so the enclosing layout cannot grow it, and the slack gets distributed as gaps between items instead.
- Impact: Pages look randomly centered or vertically scattered even though every widget's `sizeHint` is correct. Geometry dumps show correct sizes at wrong positions.
- Avoidance: Put the heading block in its own widget, add content with `alignment=Qt.AlignmentFlag.AlignTop`, and let a trailing `addStretch()` absorb the slack. Give pages that must fill height a `fill=True` flag instead of relying on size policies.
- Reflection: When sizes are right but positions are wrong, print `item.geometry()` for every layout item instead of adjusting paddings by guesswork.
- Source: 2026-12-01 interface rework; fixed in `ui/page.py` and `MainWindow.add_section`.

## 2026-12-08 - Unsigned Installer Stops On SmartScreen

- Status: active
- Pitfall: Running the freshly built NSIS setup, even when it was built locally, makes Windows launch `smartscreen.exe` and show "Windows 已保护你的电脑". A scripted silent install then blocks with no output; `Start-Process -Wait` never returns and the shell command times out.
- Impact: installer smoke tests hang for the full timeout, and the in-app one-click update can stall the same way if nobody clicks the prompt.
- Avoidance: test installers interactively once and confirm the prompt; when scripting, look for a `smartscreen` process and treat it as a blocked window rather than a slow install. Tell users to choose 「更多信息」→「仍要运行」. Code signing is the real fix.
- Reflection: a hanging GUI process with no output is usually waiting on a dialog; check for helper processes instead of raising timeouts.
- Source: 2026-12-08 v1.2 build; silent install of `dist\v1.2.0\Luma-1.2.0-Setup-x64.exe` blocked until the SmartScreen window was killed.

## 2026-12-08 - NSIS Needs UTF-8 Input Charset For Chinese Text

- Status: active
- Pitfall: `makensis` reads `.nsi` files as the ANSI code page by default. A UTF-8 script with Chinese strings fails with `Bad text encoding` at the first such line, and saving the file with a BOM fights the repository's no-BOM rule.
- Impact: build aborts even though the script is valid.
- Avoidance: pass `/INPUTCHARSET UTF8` to `makensis` (already in `packaging/build-windows.ps1`). Keep the project files UTF-8 without BOM.
- Source: 2026-12-08 installer work.


## 2026-12-02 - Separate stage controls from clock time

- Status: active
- Pitfall: Positioning colour controls by the backend clock made their spacing irregular and produced long flat stretches in the editor.
- Avoidance: Use evenly spaced stage controls when users adjust values by category. Reserve the clock scale for actual timeline views, and keep the schedule calculation in the backend.
- Source: Five-stage revision of `ui/color_curve.py` and `display/schedule.py`.
