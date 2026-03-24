# Phase 11: Trips Improvements — Implementation Plan

## Status
awaiting review

## Overview
Enhances the trips commands with:
- Trip `id` column in list output + `--limit`/`--page` pagination flags
- `trips list --route` showing per-trip route summary in human mode
- New `tyta trips show <trip-id>` command calling `GET /v1/trips/{id}`
- Human-mode renderers for all sections of a single-trip detail

## Dependencies
- Phase 9 must be complete (reuses `format_ts` from `core/config.py`)
- Phase 5 must be complete (base trips implementation)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `trips list` output includes a trip `id` column
- [ ] `trips list --limit 5 --page 2` returns the correct slice and pagination metadata
- [ ] `trips list --route` shows route summary per trip; JSON includes waypoint arrays
- [ ] `trips show <id>` renders all sections (summary, scores, HDC, behaviours, route breakdown)
- [ ] `trips show <id> -j` includes full waypoint array in the JSON envelope

## Task Breakdown
- [x] Update `core/trips.py`: add `limit`/`page` params to `list_trips`; add `get_trip` function for single-trip endpoint
- [x] Update `cli/trips.py`: add `--limit`/`--page` flags to `trips list`; add `trips show` subcommand
- [x] Update `cli/render.py`: update `_render_trips_list` with id column, pagination footer, route summary row; add `_render_trips_show`
- [x] Update `tests/test_trips.py`: cover new `trips list` params and `trips show`
- [x] Update `tests/test_render.py` if needed for new renderers

## Progress Notes
- Phase 9 is complete, `format_ts` and `convert_distance` are available
- The single-trip endpoint `GET /v1/trips/{id}` is confirmed and documented in spec
- Response shape for single trip: `{"payload": {...}}` with same trip fields (summary, scores, behaviours, hdc, route)

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/11-trips-improvements
- PR: https://github.com/Stopa/tyta-cli/pull/13
