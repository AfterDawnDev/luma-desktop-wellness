# Current Plan

1. Confirm the Activity rules before coding: default interval, single kind with rotating prompts, and how Activity shares the scheduler, merge window, idle and Do Not Disturb handling.
2. Batch A — Activity: policy, preferences, scheduler kind, popup labels, settings page, history (no schema change needed), and tests.
3. Batch B — Insights: seven-day aggregate queries over `reminder_events`, today and last-seven-day counts, completion-rate wording, empty state.
4. Batch C — start on login and interface refinement in the agreed sidebar order.
5. Verify headless after each batch and keep a local Git checkpoint.

## Change-size rule

Batch A is expected to exceed 100 lines including tests, so it needs explicit approval before editing. Batch B and C are presented the same way.
