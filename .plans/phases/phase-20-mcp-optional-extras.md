# Phase 20: MCP Optional Extras — Implementation Plan

## Status
not started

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
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `pip install tyta-cli` does NOT install `mcp`
- [ ] `pip install tyta-cli[mcp]` installs `mcp` and `tyta-mcp` entry point works
- [ ] Running `tyta-mcp` without extras raises a clear `ImportError` message telling the user to install `tyta-cli[mcp]`
- [ ] `mcpb/pyproject.toml` depends on `tyta-cli[mcp]` so the bundle gets the full stack
- [ ] README updated: CLI install stays `pipx install tyta-cli`; MCP section notes `tyta-cli[mcp]` for manual setup
- [ ] Tests still pass (test suite already has mcp installed via dev dependencies)

## Task Breakdown
- [ ] `pyproject.toml`: move `mcp (>=1.26.0,<2.0.0)` from `[project.dependencies]` to `[project.optional-dependencies]` as `mcp = ["mcp>=1.26.0,<2.0.0"]`
  - Poetry syntax: `[tool.poetry.extras]` section with `mcp = ["mcp"]` and keep `mcp` in `[tool.poetry.dependencies]` with `optional = true`
- [ ] `tyta/mcp/server.py`: wrap top-level `import mcp` / FastMCP import in a try/except that raises a clear `SystemExit` with install instructions
- [ ] `mcpb/pyproject.toml`: change dependency from `tyta-cli` to `tyta-cli[mcp]`
- [ ] README: update manual MCP setup install command to `pipx install tyta-cli[mcp]`
- [ ] Run quality gates

## Progress Notes

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/20-mcp-optional-extras
- PR: (add when opened)
