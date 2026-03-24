# Phase 15: Individual Status Endpoints — Implementation Plan

## Status
not started

## Overview
`tyta status` combines four API calls into one convenience command (a pytoyoda pattern). This phase exposes each of the four underlying endpoints as individual commands, making the tool a thinner client. `tyta status` is kept as a convenience aggregate. The remote status endpoint is surfaced as `tyta remote` (the `remote` subcommand group previously only had action commands; `tyta remote` with no subcommand will show status).

## New commands

| Command | Endpoint | Notes |
|---|---|---|
| `tyta telemetry` | `GET /v3/telemetry` | Fuel, odometer, battery levels |
| `tyta location` | `GET /v1/location` | GPS coordinates, timestamp |
| `tyta remote` (no subcommand) | `GET /v1/global/remote/status` | Lock status, caution count, occurrence date |
| `tyta health` | `GET /v1/vehiclehealth/status` | Warning lights, health alerts |

`tyta remote` with no subcommand shows the remote status. Existing subcommands (`lock`, `unlock`, `horn`, `headlights`, `hazard`, `find`) are unchanged.

## Dependencies
- Phase 14 must be complete (link: phases/phase-14-remove-trips-summary.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `tyta telemetry` hits `/v3/telemetry` and returns raw payload in envelope
- [ ] `tyta location` hits `/v1/location` and returns raw payload in envelope
- [ ] `tyta remote` (no args) hits `/v1/global/remote/status` and returns raw payload in envelope — does not conflict with existing subcommands
- [ ] `tyta health` hits `/v1/vehiclehealth/status` and returns raw payload in envelope
- [ ] `tyta status` still works and returns the same combined envelope as before
- [ ] Human-mode renderers added for all four new commands
- [ ] Tests cover happy path and auth error for each new command

## Task Breakdown
- [ ] `core/status.py` — add individual `get_telemetry()`, `get_location()`, `get_remote_status()`, `get_health()` functions (extract from `get_status()`)
- [ ] `cli/status.py` — add `tyta telemetry` and `tyta health` commands
- [ ] `cli/remote.py` — add default callback to `tyta remote` Typer app that shows remote status when no subcommand given; or add `tyta remote status` as a subcommand
- [ ] `cli/location.py` (new file) — `tyta location` command
- [ ] `cli/render.py` — add renderers for `telemetry`, `location`, `remote status`, `health`
- [ ] `cli/main.py` — register `location` app
- [ ] Tests for all new commands
- [ ] README updated with new commands
- [ ] spec.md updated with new commands in command reference

## Progress Notes

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/15-individual-status
- PR: (add when opened)
