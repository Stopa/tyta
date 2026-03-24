# Phase 12: Vehicle Info Subcommands — Implementation Plan

## Status
awaiting review

## Overview
Adds three new `tyta vehicles` subcommands that expose vehicle metadata already returned by the `/v2/vehicle/guid` endpoint: `capabilities`, `features`, and `subscriptions`. No new API calls needed — all data is in the existing vehicle list response.

## Dependencies
- Phase 9 must be complete (for `format_ts` and consistent rendering patterns)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `tyta vehicles capabilities` shows only `true` hardware and remote service flags; `--all` shows all
- [x] `tyta vehicles features` shows only `true` service flags; `--all` shows all
- [x] `tyta vehicles subscriptions` shows subscription table with dates formatted via `format_ts`

## Task Breakdown
- [x] Add `get_vehicle()` helper to `core/vehicles.py` — fetch one vehicle record by resolved VIN
- [x] Add `capabilities`, `features`, `subscriptions` commands to `cli/vehicles.py`
- [x] Add render functions `_render_vehicles_capabilities`, `_render_vehicles_features`, `_render_vehicles_subscriptions` to `cli/render.py`
- [x] Write tests in `tests/test_vehicles.py` for new core helpers
- [x] Write render tests in `tests/test_render.py` for new renderers

## Progress Notes
- Vehicle data comes from the existing `/v2/vehicle/guid` endpoint — raw API keys used (camelCase from JSON).
- `extended_capabilities` key is `extendedCapabilities` in raw JSON.
- `remote_service_capabilities` key is `remoteServiceCapabilities` in raw JSON.
- `features` key is `features` in raw JSON.
- `subscriptions` key is `subscriptions` in raw JSON.
- Subscription date fields: `subscriptionStartDate`, `subscriptionEndDate` — these are dates (YYYY-MM-DD), not full timestamps. Use format_ts for display consistency.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/12-vehicle-info
- PR: https://github.com/Stopa/tyta-cli/pull/12
