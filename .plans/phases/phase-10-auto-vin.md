# Phase 10: Auto-VIN on Login — Implementation Plan

## Status
awaiting review

## Overview
After a successful login, if the account has exactly one vehicle, automatically set that vehicle's VIN as `default_vin` in the config file. This spares users from running `tyta vehicles use <vin>` manually when they have only one car.

## Dependencies
- Phase 8 must be complete (link: phases/phase-8-human-output.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] After login with a single-vehicle account, `default_vin` is written to config automatically
- [x] The login envelope data includes the auto-set VIN message
- [x] Multi-vehicle and zero-vehicle accounts are unaffected

## Task Breakdown
- [x] Modify `core/auth.py` `login()` to accept optional `config_path` and a `ToyotaClient`-factory or direct injection so it can call `list_vehicles()`
- [x] After successful token write, build a `ToyotaClient`, call `list_vehicles()`, and if exactly one vehicle, write `default_vin` to config and include message in the return dict
- [x] Update `cli/auth.py` login command to pass `config_path` to `core/auth.login()` and surface the auto-VIN message
- [x] Add tests to `tests/test_auth.py` for the three cases: single vehicle, multiple vehicles, zero vehicles

## Progress Notes
- Phase 10 scope is narrow: only `core/auth.py` and `tests/test_auth.py` plus minimal wiring in `cli/auth.py`
- `core/auth.login()` currently returns `token_data` dict; we will return an enriched dict that may contain `auto_vin_message`
- To call `list_vehicles()` we need a `ToyotaClient` — we construct one from the freshly-written token data
- We handle API errors from vehicle listing silently (best-effort): if it fails, skip auto-VIN without failing login
- Config path must be passed down to allow tests to use tmp paths
- All 4 tests for new behavior pass: single vehicle sets VIN, multiple/zero vehicles skip, API failure silently ignored
- Total test suite: 341 tests passing, 84.6% coverage

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/10-auto-vin
- PR: https://github.com/Stopa/tyta-cli/pull/9
