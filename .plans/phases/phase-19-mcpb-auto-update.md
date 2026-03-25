# Phase 19: MCPB Venv Auto-Update — Implementation Plan

## Status
awaiting review

## Overview
The MCPB bootstrap (`mcpb/server/main.py`) creates a venv once and never updates it. When a
new release is published, users with the bundle already installed keep running the old version
of `tyta-cli` indefinitely.

Fix: read the expected version from `manifest.json` (which the release workflow keeps in sync
with the package version via `jq`), store the installed version in a `.tyta-version` sentinel
file inside the venv directory, and reinstall when they differ.

## Dependencies
- Phase 18 must be complete (link: phases/phase-18-mcp-auto-auth.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] On first launch, venv is created and `tyta-cli==<manifest_version>` is installed; `.tyta-version` is written
- [x] On subsequent launches where version matches, venv is reused with no pip call
- [x] When `manifest.json` version is bumped (simulated in tests), bootstrap reinstalls and updates `.tyta-version`
- [x] `mcpb/README.md` documents the auto-update behaviour
- [x] `mcpb/server/main.py` still works end-to-end (os.execv into venv python runs the MCP server)

## Task Breakdown
- [x] Update `mcpb/server/main.py`:
  - Read `manifest.json` from `Path(__file__).parent.parent / "manifest.json"` to get `expected_version`
  - Compute `version_file = venv_dir / ".tyta-version"`
  - `installed_version = version_file.read_text().strip() if version_file.exists() else None`
  - If `not venv_python.exists() or installed_version != expected_version`:
    - Create venv if it doesn't exist
    - `pip install --quiet tyta-cli==<expected_version>`
    - Write `expected_version` to `version_file`
  - Then `os.execv` as before
- [x] Update `mcpb/README.md` to document auto-update behaviour
- [x] Run quality gates

## Progress Notes
- Used `from loguru import logger` for logging as per conventions
- All quality gates pass: ruff, ruff format, pytest (80.49% coverage), poetry build

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/19-mcpb-auto-update
- PR: https://github.com/Stopa/tyta-cli/pull/19
