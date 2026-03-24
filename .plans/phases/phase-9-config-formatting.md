# Phase 9: Config & Formatting — Implementation Plan

## Status
awaiting review

## Overview
This phase adds `tyta config show` and `tyta config set` commands, a `format_ts` timestamp helper,
and distance unit conversion support. All human-mode renderers are updated to respect the
`date_format` and `distance_unit` config fields. A README "Configuration" section is added.

## Dependencies
- Phase 8 must be complete: phases/phase-8-human-output.md

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `tyta config show` displays all config keys and their current values
- [x] `tyta config set date_format iso` / `tyta config set distance_unit mi` persist and take effect
- [x] Timestamps in human mode respect `date_format` config
- [x] Distance values in human mode respect `distance_unit` config
- [x] README has a "Configuration" section

## Task Breakdown
- [x] Add `format_ts(iso_string, date_format)` helper to `core/config.py`
- [x] Add `convert_distance(meters, distance_unit)` helper to `core/config.py`
- [x] Create `cli/config.py` with `config show` and `config set` commands
- [x] Register `config` group in `cli/main.py`
- [x] Update `cli/render.py` to accept and use `config` in renderers; apply `format_ts` to timestamps
- [x] Update `cli/render.py` distance rendering to respect `distance_unit`
- [x] Update all CLI commands (trips, vehicles, electric, climate, remote) to pass config to `render_output`
- [x] Add render tests for config-aware formatting
- [x] Add tests for `format_ts`, `convert_distance`, and config CLI commands
- [x] Add "Configuration" section to README.md

## Progress Notes
- Previous agent set up the worktree and created the phase plan but was cut off before implementation.
- Resumed: all core functions, CLI commands, renderers, and tests written in single commit.
- 361 tests pass, coverage 84.41%, ruff/format clean, poetry build succeeds.
- PR: https://github.com/Stopa/tyta-cli/pull/10

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/9-config-formatting
- PR: https://github.com/Stopa/tyta-cli/pull/10
