# Phase 15: Individual Status Endpoints — Implementation Plan

## Status
awaiting review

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
- [x] `core/status.py` — add individual `get_telemetry()`, `get_location()`, `get_remote_status()`, `get_health()` functions (extract from `get_status()`)
- [x] `cli/status.py` — add `tyta telemetry` and `tyta health` commands
- [x] `cli/remote.py` — add default callback to `tyta remote` Typer app that shows remote status when no subcommand given
- [x] `cli/location.py` (new file) — `tyta location` command
- [x] `cli/render.py` — add renderers for `telemetry`, `location`, `remote` (status), `health`
- [x] `cli/main.py` — register `location`, `telemetry`, `health` apps
- [x] Tests for all new commands (52 new tests, coverage 80.03%)
- [x] README updated with new commands

## Progress Notes
- Decided to place `telemetry_app` and `health_app` Typer objects in `cli/status.py` and register them from `cli/main.py` as top-level commands, since they're closely related to the status module.
- `cli/location.py` is a new standalone file following the same pattern as other CLI modules.
- `tyta remote` callback uses `ctx.invoked_subcommand is None` to detect when no subcommand was given, then shows remote status.
- All quality gates pass: ruff, ruff-format, pytest (80.03%), poetry build, pre-commit.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/15-individual-status
- PR: https://github.com/Stopa/tyta-cli/pull/16
