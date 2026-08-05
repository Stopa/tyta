# Phase 23: Toyota API Migration (v2.0.0 Breaking Release) — Implementation Plan

## Status
complete

## Overview
Toyota retired the legacy `/v1/global/remote/*` endpoints behind AWS SigV4/IAM auth, which
Bearer-token-only clients (including tyta) cannot satisfy. This surfaced as `tyta climate on`
returning a 403 `APIGW-403 Unauthorized`. The OEM app kept working because it authenticates
differently — this was not an entitlement or vehicle-side issue.

Root cause and correct new endpoint paths were found by reading the
[pytoyoda](https://github.com/pytoyoda/pytoyoda) reference library's `const.py` and model
definitions, which had already migrated. Per the user's explicit decision, this migration also
removes `climate set` entirely rather than reimplementing it against a settings-only-read new API
— this is shipped as a breaking `2.0.0` release.

## Dependencies
None — hotfix on top of Phase 22 (`main` at the time).

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] `tyta climate status`, `climate settings`, `climate on`, `climate off` work against the real
      Toyota API (confirmed live against the user's own vehicle)
- [x] `tyta status` (and the aggregate remote-status call within it) uses the new vehicle-status
      endpoint
- [x] `climate set` removed entirely (CLI command, core function, renderer, README docs) — no
      settings-write capability exists in the new API
- [x] All renderers and tests updated to the new response model shapes
- [x] `send_climate_on` includes a valid `temperature` value — the new `/v2/remote/climate-control`
      endpoint rejects a bare `{"command": "start"}` with `"Temperature value should be a multiple
      of 0.5"`
- [x] `pyproject.toml` version bumped to `2.0.0`
- [x] Full test suite passes except for known pre-existing/environmental failures (see Progress
      Notes)
- [x] `ruff check` clean

## Task Breakdown
- [x] Research: confirm root cause (AWS SigV4/IAM gate on legacy endpoints) and find correct new
      endpoint paths via `pytoyoda`
- [x] `tyta/core/climate.py`: update endpoint constants to
      `/v1/vehicle/climate-status`, `/v1/vehicle/climate-settings`, `/v2/remote/climate-control`;
      remove `update_climate_settings`
- [x] `tyta/core/status.py`: update `VEHICLE_GLOBAL_REMOTE_STATUS_ENDPOINT` to `/v1/vehicle/status`
- [x] `tyta/cli/climate.py`: remove `climate set` command and its async helper
- [x] `tyta/cli/render.py`: remove `_render_climate_set`; rewrite climate status/settings
      rendering for the new model shape (string-enum `status`, `{value, unit}` temperature dicts,
      `heatingOptions`/`seatOptions` instead of `options`/`acOperations`/`settingsOn`)
- [x] `README.md`: remove `climate set` docs; update `climate_status` MCP tool table description
- [x] `mcpb/manifest.json`, `tyta/mcp/tools.py`, `tyta/mcp/server.py`: update `climate_status` tool
      descriptions away from stale "on/off, defoggers" language
- [x] `pyproject.toml`: bump version `1.0.0` → `2.0.0`
- [x] Rewrite `tests/test_climate.py`, update `tests/test_render.py`,
      `tests/test_cli_human_output.py` for new fixtures/shapes
- [x] Bulk-fix stale `/v1/global/remote/status` references across `tests/test_status.py`,
      `tests/test_individual_status.py`, `tests/test_mcp.py`, `tests/test_client.py`
- [x] Live-test against the user's real vehicle (user watched the car): `climate on` initially
      failed with `"Temperature value should be a multiple of 0.5"` even after the endpoint
      migration
- [x] Root-cause and fix the live failure: `send_climate_on` now fetches current climate settings
      first and echoes the saved `temperature` back into the start command body
- [x] Update `tests/test_climate.py` start-command tests to mock the new GET climate-settings call
      and assert the echoed temperature
- [x] Full regression pass + `ruff check`

## Progress Notes
- `climate lock/unlock/horn/lights/hazard/find` (`tyta/core/remote.py`,
  `/v1/global/remote/command`) is **explicitly out of scope** — pytoyoda has not migrated this
  endpoint either, and verifying a fix requires live vehicle actuation the user did not request
  here. It will still 403 until Toyota's remote-command endpoint is confirmed migrated.
- `send_climate_off` was left sending a bare `{"command": "stop"}` — the temperature validation
  error was only observed on `start`; stop is unaffected since there is no target temperature to
  validate.
- 6 pre-existing/environmental test failures were confirmed (via `git stash` comparison against
  unmodified `main`) to be unrelated to this migration and out of scope: `test_electric.py`,
  `test_individual_status.py` (x2), `test_status.py` auto-select warning tests, and
  `test_mcp.py::TestToolRegistration` (x2, requires `mcp` optional extras not installed in the ad
  hoc local test venv).
- Local test environment was set up with `uv` (venv + `uv pip install pytest pytest-asyncio
  pytest-cov respx ruff`) since `poetry` was not available in this environment; `uv.lock` is
  gitignored — `poetry.lock` remains the project's real lockfile.
- Verified live end-to-end against the user's own Toyota account and vehicle (`climate on`) —
  confirmed working after the temperature fix.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: fix/toyota-api-migration
- PR: (not yet opened)
