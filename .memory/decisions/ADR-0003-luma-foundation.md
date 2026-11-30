# ADR-0003: Luma Foundation

- Status: accepted
- Date: 2026-11-30
- Source: `docs/TECHNICAL_RESEARCH.md` and user approval.

Luma is a standalone Python/PySide6 project. Adopt the relevant lifecycle and UI patterns from OpenCareEyes. Record the source and license of any reused implementation when it is imported. Use Pausetta as a scheduling behavior reference.

Luma source uses Apache-2.0. Keep configuration and application data in the approved Luma directories. Keep Windows integrations behind adapters. Windows Gamma changes require explicit opt-in and device compatibility checks; restore supported displays to the original settings where verifiable.

Phase 2 establishes the application lifecycle, tray, single instance and configuration. Reminder and display backends follow in Phase 3.
