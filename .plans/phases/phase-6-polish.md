# Phase 6: Polish — Implementation Plan

## Status
in progress

## Overview
Final polish pass before CI/CD phase. This phase delivers a complete README (install, quickstart,
full command reference, env vars table), verifies the `--debug` flag is wired through all paths,
reviews all error messages for clarity, and confirms every acceptance criterion from earlier phases
still holds.

## Dependencies
- Phase 3 must be complete: [phase-3-vehicles-status.md](phase-3-vehicles-status.md)
- Phase 4 must be complete: [phase-4-electric-climate.md](phase-4-electric-climate.md)
- Phase 5 must be complete: [phase-5-trips-remote.md](phase-5-trips-remote.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] README covers install, quickstart, all commands
- [x] README includes environment variables table
- [x] `--debug` flag wired through all paths
- [x] Error messages are clear and consistent

## Task Breakdown
- [x] Write comprehensive README: install, quickstart, command reference, env vars table
- [x] Verify `--debug` is handled in all CLI modules
- [x] Review error messages across all modules
- [x] Create phase plan document
- [x] Run all quality gates

## Progress Notes

### --debug flag review
All CLI modules (`auth.py`, `vehicles.py`, `status.py`, `electric.py`, `climate.py`, `trips.py`,
`remote.py`) correctly read `debug` from state and print tracebacks on stderr when `--debug` is
set. The `loguru` suppression pattern in `main.py` is correct per spec.

### Error message review
All error messages use the standard envelope format with `ok: false` and a structured `error`
object. Error codes match the spec table exactly. The traceback-on-debug pattern is consistently
applied everywhere an exception is caught.

### README
Rewrote README from the minimal stub. Now covers:
- Installation via pipx
- Quick start (login → status → set default VIN)
- All commands grouped by subcommand
- Global options table
- Environment variables table
- Output format description (envelope + error codes)
- Exit codes table

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/6-polish
- PR: https://github.com/Stopa/mytoyota-cli/pull/5
