# Phase 20: MCP Optional Extras — Implementation Plan

## Status
in progress

## Overview
`mcp` is currently a hard dependency of `tyta-cli`, meaning every CLI-only user pulls in the
MCP SDK even if they never use `tyta-mcp`. Move it to an optional extras group so plain
`pip install tyta-cli` stays lean, while `pip install tyta-cli[mcp]` gets the full MCP stack.

The `tyta-mcp` entry point and `tyta/mcp/` module remain in the package; they just fail with a
clear error if the extras weren't installed.

## Dependencies
- Phase 18 must be complete (link: phases/phase-18-mcp-auto-auth.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `pip install tyta-cli` does NOT install `mcp`
- [x] `pip install tyta-cli[mcp]` installs `mcp` and `tyta-mcp` entry point works
- [x] Running `tyta-mcp` without extras raises a clear `ImportError` message telling the user to install `tyta-cli[mcp]`
- [x] `mcpb/pyproject.toml` depends on `tyta-cli[mcp]` so the bundle gets the full stack
- [x] README updated: CLI install stays `pipx install tyta-cli`; MCP section notes `tyta-cli[mcp]` for manual setup
- [x] Tests still pass (test suite already has mcp installed via dev dependencies)

## Task Breakdown
- [x] `pyproject.toml`: move `mcp (>=1.26.0,<2.0.0)` from `[project.dependencies]` to `[project.optional-dependencies]` as `mcp = ["mcp>=1.26.0,<2.0.0"]`
  - Poetry syntax: `[tool.poetry.extras]` section with `mcp = ["mcp"]` and keep `mcp` in `[tool.poetry.dependencies]` with `optional = true`
- [x] `tyta/mcp/server.py`: wrap top-level `import mcp` / FastMCP import in a try/except that raises a clear `SystemExit` with install instructions
- [x] `mcpb/pyproject.toml`: change dependency from `tyta-cli` to `tyta-cli[mcp]`
- [x] README: update manual MCP setup install command to `pipx install tyta-cli[mcp]`
- [x] Run quality gates

## Progress Notes
- Removed `mcp` from `[project.dependencies]` in pyproject.toml
- Added `[project.optional-dependencies]` with `mcp = ["mcp>=1.26.0,<2.0.0"]`
- Added `[tool.poetry.extras]` section with `mcp = ["mcp"]`
- Wrapped `from mcp.server.fastmcp import FastMCP` in try/except ImportError in server.py
  - On ImportError: prints to stderr and calls sys.exit(1)
- Updated mcpb/pyproject.toml to depend on `tyta-cli[mcp]`
- Updated README Option 2 (Manual setup) to use `pipx install "tyta-cli[mcp]"`
- All quality gates pass: ruff check, ruff format, pytest (80.49% coverage), poetry build

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/20-mcp-optional-extras
- PR: https://github.com/Stopa/tyta-cli/pull/20
