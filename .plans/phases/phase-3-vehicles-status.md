# Phase 3: Vehicles & Status — Implementation Plan

## Status
awaiting review

## Overview
This phase adds vehicle listing, VIN resolution, and the status command. It builds
on Phase 2's `ToyotaClient` to call the vehicle and status endpoints.

## Dependencies
- Phase 2 must be complete: phases/phase-2-http-client.md

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `toyota vehicles list` lists account vehicles
- [ ] `toyota vehicles use <vin>` validates against API and persists VIN
- [ ] `toyota status` returns dashboard/location/lock/health envelope
- [ ] VIN resolution follows the documented 4-step order, with warning on auto-select
- [ ] Null vehicle entries from API are filtered before processing

## Task Breakdown
- [x] Create phase plan document
- [x] `core/vehicles.py` — `list_vehicles()`, VIN resolution (all 4 paths)
- [x] `cli/vehicles.py` — `toyota vehicles list/use`
- [x] `core/status.py` — `get_status()` (telemetry, location, lock status, health)
- [x] `cli/status.py` — `toyota status`
- [x] Tests: VIN resolution order, warning on auto-select, status output shape
- [x] All quality gates pass

## Progress Notes
- Endpoints used:
  - `/v2/vehicle/guid` — GET vehicles list
  - `/v1/location` — GET vehicle location (per-VIN)
  - `/v1/vehiclehealth/status` — GET vehicle health (per-VIN)
  - `/v1/global/remote/status` — GET remote/lock status (per-VIN)
  - `/v3/telemetry` — GET telemetry/dashboard (per-VIN)
- VIN resolution: --vin flag > TOYOTA_VIN env > config default_vin > single-vehicle auto-select
- Null entries in vehicle list API response must be filtered before processing
- `get_status()` calls all 4 endpoints (telemetry, location, lock status, health) and merges them

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/3-vehicles-status
- PR: https://github.com/Stopa/mytoyota-cli/pull/2
