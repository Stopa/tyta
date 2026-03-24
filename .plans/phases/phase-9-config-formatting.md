# Phase 9: Config & Formatting — Implementation Plan

## Status
in progress

## Overview
This phase adds `tyta config show` and `tyta config set` commands, a `format_ts` timestamp helper,
and distance unit conversion support. All human-mode renderers are updated to respect the
`date_format` and `distance_unit` config fields. A README "Configuration" section is added.

## Dependencies
- Phase 8 must be complete: phases/phase-8-human-output.md

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `tyta config show` displays all config keys and their current values
- [ ] `tyta config set date_format iso` / `tyta config set distance_unit mi` persist and take effect
- [ ] Timestamps in human mode respect `date_format` config
- [ ] Distance values in human mode respect `distance_unit` config
- [ ] README has a "Configuration" section

## Task Breakdown
- [ ] Add `format_ts(iso_string, date_format)` helper to `core/config.py`
- [ ] Create `cli/config.py` with `config show` and `config set` commands
- [ ] Register `config` group in `cli/main.py`
- [ ] Update `cli/render.py` to accept and use `config` in renderers; apply `format_ts` to timestamps
- [ ] Update `cli/render.py` distance rendering to respect `distance_unit`
- [ ] Update all CLI commands to pass config to `render_output`
- [ ] Add render tests for config-aware formatting
- [ ] Add tests for `format_ts` and config CLI commands
- [ ] Add "Configuration" section to README.md

## Progress Notes
- Starting implementation in worktree at ../tyta-cli-phase-9
- The render.py `render_output` signature needs to accept config dict; all callers need updating

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/9-config-formatting
- PR: (add when opened)
