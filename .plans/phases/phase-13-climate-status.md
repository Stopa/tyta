# Phase 13: Enhanced Climate & Status — Implementation Plan

## Status
awaiting review

## Overview
Extends the climate status and settings responses with additional fields surfaced
by the Toyota API. Also extends the `tyta status` command with `caution_overall_count`
and `occurrence_date` from `RemoteStatusModel`.

## Dependencies
- Phase 9 must be complete (format_ts helper available in core/config.py)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `tyta climate status` shows current temp, target temp, started_at, duration, defogger status
- [x] `tyta climate settings` shows AC operations with per-parameter enabled/available flags
- [x] `tyta status` shows caution count and occurrence date

## Task Breakdown
- [x] `tyta climate status` — extend response envelope with: current_temperature, target_temperature, started_at, duration, options.front_defogger, options.rear_defogger
- [x] Update `_render_climate_status` in cli/render.py to show new fields
- [x] `tyta climate settings` — extend response envelope with ac_operations list
- [x] Update `_render_climate_settings` in cli/render.py to show ac_operations panels
- [x] `tyta status` — extend response envelope with caution_overall_count and occurrence_date from remote_status payload
- [x] Update `_render_status` in cli/render.py to show caution count and occurrence date
- [x] Add/extend tests in test_climate.py for new fields
- [x] Add/extend tests in test_render.py for new render sections
- [x] All quality gates pass

## Progress Notes
- The `get_climate_status` function already returns the raw `payload` dict from the API.
  The payload already includes `currentTemperature`, `targetTemperature`, `startedAt`,
  `duration`, and `options` — these are already in the envelope JSON data.
  The CLI render function just needs to display them.
- The `get_climate_settings` function already returns the raw `payload` dict which includes
  `acOperations` — the CLI render just needs to display it.
- The `get_status` function returns `remote_status` which already includes
  `cautionOverallCount` and `occurrenceDate` — the CLI render needs to surface them.
- No core layer changes required — the data is already flowing through.
  Only render.py and tests need updating.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/13-climate-status
- PR: https://github.com/Stopa/tyta-cli/pull/11
