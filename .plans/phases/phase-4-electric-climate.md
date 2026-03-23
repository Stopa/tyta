# Phase 4: Electric & Climate — Implementation Plan

## Status
awaiting review

## Overview
This phase implements all `toyota electric` and `toyota climate` commands.
Electric commands cover: status, refresh (with 12V warning), charge-now, reserve-charge, set-charging-time.
Climate commands cover: status, settings, set (read-modify-write), on, off.

## Dependencies
- Phase 3 must be complete (phases/phase-3-vehicles-status.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `toyota electric status` returns correct envelope with EV battery/charging data
- [x] `toyota electric refresh` always includes 12V battery warning in `warnings`
- [x] `toyota electric charge-now` returns command_queued envelope
- [x] `toyota electric reserve-charge` with --day/--start accepts schedule and returns command_queued
- [x] `toyota electric set-charging-time` with --day/--start accepts schedule and returns command_queued
- [x] `toyota climate status` returns climate status envelope
- [x] `toyota climate settings` returns climate settings envelope
- [x] `toyota climate set` uses read-modify-write (fetch current, apply flags, PUT back)
- [x] `toyota climate on` and `toyota climate off` return command_queued envelopes
- [x] `--on` and `--off` on `climate set` are mutually exclusive (Typer rejects both)
- [x] `--charge-type` defaults to `startOnly`; `startEnd` required when `--end` is provided

## Task Breakdown
- [x] Create `core/electric.py` with all electric business logic
- [x] Create `cli/electric.py` with Typer commands
- [x] Create `core/climate.py` with all climate business logic
- [x] Create `cli/climate.py` with Typer commands
- [x] Register electric and climate sub-apps in `cli/main.py`
- [x] Create `tests/test_electric.py`
- [x] Create `tests/test_climate.py`
- [x] Run all quality gates

## Progress Notes
- Endpoint constants sourced from `../pytoyoda/pytoyoda/const.py`
- Electric endpoints:
  - GET  /v1/global/remote/electric/status
  - POST /v1/global/remote/electric/realtime-status
  - POST /v1/global/remote/electric/command
- Climate endpoints:
  - GET  /v1/global/remote/climate-status
  - POST /v1/global/remote/refresh-climate-status
  - GET  /v1/global/remote/climate-settings
  - PUT  /v1/global/remote/climate-settings
  - POST /v1/global/remote/climate-control
- `climate set` uses PUT on climate-settings after GET to read current state
- `climate on/off` uses POST on climate-control with command "start"/"stop"
- `charge-now` uses POST /v1/global/remote/electric/command with command=CHARGE_NOW
- `reserve-charge` uses POST /v1/global/remote/electric/command with command=RESERVE_CHARGE
- `set-charging-time` uses POST /v1/global/remote/electric/command with command=SET_CHARGING_TIME

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/4-electric-climate
- PR: https://github.com/Stopa/mytoyota-cli/pull/4

## Final Notes
- All 4 quality gates pass: ruff check, ruff format, pytest (81% coverage, 211 tests), poetry build
- Pre-commit hooks (ruff + codespell) pass on all committed files
- `electric refresh` always appends EV_12V_WARNING to the warnings array, even when auto-select warning is also present
- `climate set` uses GET/modify/PUT pattern — fetches current settings payload and applies only the provided overrides
- `--on/--off` mutual exclusion is enforced in the Typer command before async execution (exit code 2)
- `--charge-type` auto-upgrades from `startOnly` to `startEnd` when `--end` is provided
