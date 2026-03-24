# Phase 17: MCP Server — Implementation Plan

## Status
not started

## Overview
Add a `tyta/mcp/` module that exposes tyta-cli operations as MCP (Model Context Protocol) tools. This allows AI assistants (Claude, etc.) to call tyta commands directly as structured tool calls, using the same `core/` functions the CLI uses — no duplication of business logic. Entry point: `tyta-mcp` (or `tyta mcp serve`).

`core/` was designed from the start to be decoupled from `cli/` for exactly this purpose.

## Dependencies
- Phase 15 must be complete (link: phases/phase-15-individual-status.md) — ensures all individual endpoints are available as tools

## MCP Tools to expose

Each tool maps to one `core/` function:

| MCP Tool | Core function | Description |
|---|---|---|
| `auth_status` | `core.auth.load_token` | Check authentication status |
| `vehicles_list` | `core.vehicles.list_vehicles` | List account vehicles |
| `telemetry` | `core.status.get_telemetry` | Fuel, odometer, battery |
| `location` | `core.status.get_location` | GPS coordinates |
| `remote_status` | `core.status.get_remote_status` | Lock status, caution alerts |
| `health` | `core.status.get_health` | Vehicle health warnings |
| `electric_status` | `core.electric.get_electric_status` | EV battery, charging |
| `climate_status` | `core.climate.get_climate_status` | Climate state |
| `trips_list` | `core.trips.list_trips` | Trip history |
| `trips_show` | `core.trips.get_trip` | Single trip detail |
| `remote_lock` | `core.remote.lock` | Lock doors |
| `remote_unlock` | `core.remote.unlock` | Unlock doors |
| `remote_horn` | `core.remote.horn` | Sound horn |
| `remote_find` | `core.remote.find` | Flash lights + horn |

Write-operations (`remote_lock`, `remote_unlock`, `remote_horn`, `remote_find`) should include a `confirm: bool` parameter that must be `true` for the action to proceed — prevents accidental execution by an AI agent.

## Acceptance Criteria
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `tyta/mcp/` module exists with no imports from `tyta/cli/`
- [ ] All tools listed above are registered and functional
- [ ] Write-operation tools require `confirm: true`
- [ ] MCP server runs via `tyta mcp serve` or standalone `tyta-mcp`
- [ ] VIN resolution (the 4-step order) works in the MCP context
- [ ] Auth token is loaded from the standard token file path (respects `TOYOTA_AUTH_FILE`)
- [ ] README documents MCP server usage and how to add it to Claude Desktop config
- [ ] Tests cover tool registration and at least one happy-path call per tool

## Task Breakdown
- [ ] Add `mcp` dependency to `pyproject.toml` (Anthropic's `mcp` Python SDK)
- [ ] `tyta/mcp/__init__.py`
- [ ] `tyta/mcp/server.py` — MCP server setup, tool registration
- [ ] `tyta/mcp/tools.py` — tool implementations (thin wrappers around `core/`)
- [ ] `cli/main.py` — add `tyta mcp serve` subcommand (or add `tyta-mcp` entry point in `pyproject.toml`)
- [ ] `tests/test_mcp.py` — tool registration and happy-path tests
- [ ] README: "MCP Server" section with Claude Desktop JSON config snippet

## Progress Notes

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/17-mcp-server
- PR: (add when opened)
