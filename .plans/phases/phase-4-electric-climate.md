# Phase 4: Electric & Climate — Implementation Plan

## Status
in progress

## Overview
This phase implements all `toyota electric` and `toyota climate` commands.
Electric commands cover: status, refresh (with 12V warning), charge-now, reserve-charge, set-charging-time.
Climate commands cover: status, settings, set (read-modify-write), on, off.

## Dependencies
- Phase 3 must be complete (phases/phase-3-vehicles-status.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `toyota electric status` returns correct envelope with EV battery/charging data
- [ ] `toyota electric refresh` always includes 12V battery warning in `warnings`
- [ ] `toyota electric charge-now` returns command_queued envelope
- [ ] `toyota electric reserve-charge` with --day/--start accepts schedule and returns command_queued
- [ ] `toyota electric set-charging-time` with --day/--start accepts schedule and returns command_queued
- [ ] `toyota climate status` returns climate status envelope
- [ ] `toyota climate settings` returns climate settings envelope
- [ ] `toyota climate set` uses read-modify-write (fetch current, apply flags, PUT back)
- [ ] `toyota climate on` and `toyota climate off` return command_queued envelopes
- [ ] `--on` and `--off` on `climate set` are mutually exclusive (Typer rejects both)
- [ ] `--charge-type` defaults to `startOnly`; `startEnd` required when `--end` is provided

## Task Breakdown
- [ ] Create `core/electric.py` with all electric business logic
- [ ] Create `cli/electric.py` with Typer commands
- [ ] Create `core/climate.py` with all climate business logic
- [ ] Create `cli/climate.py` with Typer commands
- [ ] Register electric and climate sub-apps in `cli/main.py`
- [ ] Create `tests/test_electric.py`
- [ ] Create `tests/test_climate.py`
- [ ] Run all quality gates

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
- PR: (add when opened)
