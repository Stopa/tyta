# Phase 17: MCP Server — Implementation Plan

## Status
in progress

## Overview
Add a `tyta/mcp/` module that exposes tyta-cli operations as MCP (Model Context Protocol) tools. This allows AI assistants (Claude, etc.) to call tyta commands directly as structured tool calls, using the same `core/` functions the CLI uses — no duplication of business logic.

`core/` was designed from the start to be decoupled from `cli/` for exactly this purpose.

**Distribution:** The MCP server ships in the same `tyta-cli` PyPI package — no separate install. A second entry point `tyta-mcp` is added to `pyproject.toml`. Users who already have `pipx install tyta-cli` get it automatically on upgrade. They then register it in their MCP client config.

**Authentication prerequisite:** Users must run `tyta auth login` before the MCP server can make API calls. The server reads the token from the standard file path (same as the CLI).

## Dependencies
- Phase 15 must be complete (link: phases/phase-15-individual-status.md) — ensures all individual endpoints are available as tools

## MCP Tools to expose

Each tool maps to one `core/` function:

| MCP Tool | Core function | Description |
|---|---|---|
| `auth_status` | `core.auth.load_token` | Check authentication status and token expiry |
| `vehicles_list` | `core.vehicles.list_vehicles` | List account vehicles |
| `telemetry` | `core.status.get_telemetry` | Fuel level, odometer, 12V battery |
| `location` | `core.status.get_location` | GPS coordinates and timestamp |
| `remote_status` | `core.status.get_remote_status` | Lock status, caution count |
| `health` | `core.status.get_health` | Warning lights, health alerts |
| `electric_status` | `core.electric.get_electric_status` | EV battery level, charging status, range |
| `climate_status` | `core.climate.get_climate_status` | Climate on/off, temp, defoggers |
| `trips_list` | `core.trips.list_trips` | Trip history with optional date range |
| `trips_show` | `core.trips.get_trip` | Full detail for a single trip by ID |
| `remote_lock` | `core.remote.lock` | Lock doors |
| `remote_unlock` | `core.remote.unlock` | Unlock doors |
| `remote_horn` | `core.remote.horn` | Sound horn |
| `remote_find` | `core.remote.find` | Flash lights + sound horn |

Write-operations (`remote_lock`, `remote_unlock`, `remote_horn`, `remote_find`) must include a `confirm: bool` parameter that must be `true` for the action to proceed — prevents accidental execution by an AI agent.

All vehicle-specific tools accept an optional `vin: str` parameter. VIN resolution follows the standard 4-step order: parameter → `TOYOTA_VIN` env var → config default → single-vehicle auto-select.

## Acceptance Criteria
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `tyta/mcp/` module exists with no imports from `tyta/cli/`
- [x] All tools listed above are registered and callable
- [x] Write-operation tools are blocked without `confirm: true`
- [x] `tyta-mcp` entry point works after `pipx install tyta-cli`
- [x] VIN resolution (the 4-step order) works in MCP context
- [x] Auth token loaded from standard path; respects `TOYOTA_AUTH_FILE` env var
- [x] Tests cover tool registration and at least one happy-path call per tool
- [x] README "MCP Server" section covers: install, auth prereq, Claude Desktop config, all tools listed
- [x] `docs/mcp.md` (or inline in README) includes complete Claude Desktop JSON snippet

## Task Breakdown
- [x] Add `mcp` to `pyproject.toml` dependencies (Anthropic's `mcp` Python SDK)
- [x] Add `tyta-mcp` entry point to `pyproject.toml`:
  ```toml
  [project.scripts]
  tyta = "tyta.cli.main:app"
  tyta-mcp = "tyta.mcp.server:main"
  ```
- [x] `tyta/mcp/__init__.py`
- [x] `tyta/mcp/server.py` — MCP server setup, `main()` entry point, tool registration
- [x] `tyta/mcp/tools.py` — tool implementations (thin async wrappers around `core/`)
- [x] `tests/test_mcp.py` — tool registration and happy-path tests (mock HTTP boundary with `respx`)
- [x] README: "MCP Server" section — see Documentation Requirements below

## Documentation Requirements

The README must include a "MCP Server" section covering:

1. **What it is** — one sentence explaining MCP and use case

2. **Prerequisites** — must be authenticated first:
   ```bash
   tyta auth login
   ```

3. **Installation** — same package, no extra step:
   ```bash
   pipx install tyta-cli   # already installed if using tyta CLI
   ```

4. **Claude Desktop config** — exact JSON snippet to paste into `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) / `%APPDATA%\Claude\claude_desktop_config.json` (Windows):
   ```json
   {
     "mcpServers": {
       "tyta": {
         "command": "tyta-mcp"
       }
     }
   }
   ```
   Note: if using `pipx`, the full path may be needed: `~/.local/bin/tyta-mcp`

5. **Available tools table** — all 14 tools with a one-line description each

6. **Safety note** — write-operation tools (`remote_lock`, `remote_unlock`, `remote_horn`, `remote_find`) require `confirm: true` to execute

## Progress Notes

- Used FastMCP from Anthropic's `mcp` SDK (v1.26.0). All 14 tools registered successfully.
- Write operations use a sentinel `_CONFIRM_ERROR` dict returned when `confirm=False`; no exception raised, just a clear response message.
- Tools module uses lazy imports inside tool functions to keep startup time fast.
- `auth_status` is synchronous (no await needed) since `core.auth.status()` is sync.
- Coverage: tyta/mcp/tools.py 99%, tyta/mcp/server.py 69% (uncovered lines are FastMCP internals only triggered at runtime).
- All quality gates pass. 477 tests, 80.49% total coverage.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/17-mcp-server
- PR: https://github.com/Stopa/tyta-cli/pull/17
