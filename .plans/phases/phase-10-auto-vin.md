# Phase 10: Auto-VIN on Login — Implementation Plan

## Status
in progress

## Overview
After a successful login, if the account has exactly one vehicle, automatically set that vehicle's VIN as `default_vin` in the config file. This spares users from running `tyta vehicles use <vin>` manually when they have only one car.

## Dependencies
- Phase 8 must be complete (link: phases/phase-8-human-output.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] After login with a single-vehicle account, `default_vin` is written to config automatically
- [ ] The login envelope data includes the auto-set VIN message
- [ ] Multi-vehicle and zero-vehicle accounts are unaffected

## Task Breakdown
- [ ] Modify `core/auth.py` `login()` to accept optional `config_path` and a `ToyotaClient`-factory or direct injection so it can call `list_vehicles()`
- [ ] After successful token write, build a `ToyotaClient`, call `list_vehicles()`, and if exactly one vehicle, write `default_vin` to config and include message in the return dict
- [ ] Update `cli/auth.py` login command to pass `config_path` to `core/auth.login()` and surface the auto-VIN message
- [ ] Add tests to `tests/test_auth.py` for the three cases: single vehicle, multiple vehicles, zero vehicles

## Progress Notes
- Phase 10 scope is narrow: only `core/auth.py` and `tests/test_auth.py` plus minimal wiring in `cli/auth.py`
- `core/auth.login()` currently returns `token_data` dict; we will return an enriched dict that may contain `auto_vin_message`
- To call `list_vehicles()` we need a `ToyotaClient` — we construct one from the freshly-written token data
- We handle API errors from vehicle listing silently (best-effort): if it fails, skip auto-VIN without failing login
- Config path must be passed down to allow tests to use tmp paths

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/10-auto-vin
- PR: (add when opened)
