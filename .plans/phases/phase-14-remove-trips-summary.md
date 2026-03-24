# Phase 14: Remove trips summary — Implementation Plan

## Status
not started

## Overview
`tyta trips summary` is a client-side aggregation of the trips list response — it is not backed by a distinct Toyota API endpoint. The `summary=true` parameter on the trips list endpoint includes per-trip summary fields per trip; our code then sums these up (total distance, total duration, average score) client-side, mirroring what pytoyoda's `Summary` classes do. This is misleading (it implies a server-side aggregate exists) and silently undercounts any period with more than 50 trips due to the hardcoded `limit=50`. The command is removed rather than fixed because it provides no data that `trips list --json` does not already expose.

## Dependencies
- Phase 11 must be complete (link: phases/phase-11-trips-improvements.md) — Phase 11 touches trips.py and render.py; no conflict after merge

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `tyta trips summary` command is removed — `tyta trips summary` returns an error or "command not found" (Typer)
- [ ] `get_summary` function removed from `tyta/core/trips.py`
- [ ] `_render_trips_summary` removed from `tyta/cli/render.py`
- [ ] All associated tests removed from `tests/test_trips.py` and `tests/test_render.py`
- [ ] README updated to remove any mention of `trips summary`
- [ ] spec.md updated to remove `trips summary` from command reference

## Task Breakdown
- [ ] Remove `get_summary` from `tyta/core/trips.py` (and the `calendar` import if it becomes unused)
- [ ] Remove `trips_summary` command and `_trips_summary` from `tyta/cli/trips.py`
- [ ] Remove `_render_trips_summary` from `tyta/cli/render.py` and its `_RENDERERS` entry
- [ ] Remove all `trips summary` tests from `tests/test_trips.py` and `tests/test_render.py`
- [ ] Update README.md — remove `trips summary` from the command list
- [ ] Update `.plans/spec.md` — remove `trips summary` from command reference and Phase 5 acceptance criteria
- [ ] Run quality gates; verify coverage still meets 80%

## Progress Notes
Rationale: `summary=true` on the trips list endpoint includes per-trip `summary` fields (not an aggregate). The aggregate totals were computed client-side in the render layer, summing up to `limit=50` trips — silently wrong for busy periods.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/14-remove-trips-summary
- PR: (add when opened)
