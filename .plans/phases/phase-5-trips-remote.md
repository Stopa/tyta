# Phase 5: Trips & Remote Commands — Implementation Plan

## Status
awaiting review

## Overview
Implements the `toyota trips` and `toyota remote` command groups. Trips provides
historical trip data and summaries. Remote commands (lock, unlock, horn,
headlights, hazard, find) are fire-and-forget and return a `command_queued`
envelope immediately.

## Dependencies
- Phase 3 must be complete: phases/phase-3-vehicles-status.md

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `toyota trips list` defaults to last 30 days; `--from`/`--to` accept YYYY-MM-DD
- [ ] `toyota trips list --routes` includes per-trip route geometry
- [ ] `toyota trips summary` supports `--period day|week|month|year` (default: month)
- [ ] Date ranges for summary are computed correctly per period
- [ ] All `toyota remote` commands return `command_queued` envelope
- [ ] `headlights` and `hazard` are Typer subcommand groups with `on`/`off` subcommands
- [ ] `find` flashes lights + sounds horn
- [ ] `--wait` flag is not implemented on any remote command
- [ ] Tests for trips and remote achieve ≥80% overall coverage

## Task Breakdown
- [x] Create phase plan
- [x] `core/trips.py` — list_trips(), get_summary()
- [x] `cli/trips.py` — `trips list` and `trips summary` commands
- [x] `core/remote.py` — send_remote_command()
- [x] `cli/remote.py` — lock, unlock, horn, headlights on/off, hazard on/off, find
- [x] `tests/test_trips.py`
- [x] `tests/test_remote.py`
- [x] Register trips and remote sub-apps in cli/main.py
- [x] All quality gates pass

## Progress Notes
- Using `/v1/trips` endpoint with query params: from, to, route, summary, limit, offset
- Remote commands use `/v1/global/remote/command` endpoint with POST
- CommandType values from pytoyoda reference:
  - lock: "door-lock", unlock: "door-unlock"
  - horn: "sound-horn"
  - headlights on: "headlight-on", off: "headlight-off"
  - hazard on: "hazard-on", off: "hazard-off"
  - find: "find-vehicle" (flashes lights + sounds horn per API)
- Date range calculation for summary periods computed manually in Python
- `trips list` sends route=True when --routes flag passed
- `trips summary` also uses the trips endpoint with summary=True

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/5-trips-remote
- PR: https://github.com/Stopa/mytoyota-cli/pull/3
