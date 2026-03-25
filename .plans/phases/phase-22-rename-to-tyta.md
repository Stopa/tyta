# Phase 22: Rename Package `tyta-cli` → `tyta` — Implementation Plan

## Status
complete

## Overview
The package was named `tyta-cli` on PyPI but exposes a module named `tyta` and commands `tyta` /
`tyta-mcp`. The CLI branding has always been `tyta`; the `-cli` suffix is vestigial and the project
has grown beyond a pure CLI (it now includes an MCP server and MCPB bundle). The user has confirmed
`tyta` is available on PyPI and that there are no existing users — the old package will be deleted
from PyPI before this phase ships.

The GitHub repository rename (`tyta-cli` → `tyta`) will be done manually by the user after this
phase is merged; the agent does not need to handle it.

## Dependencies
None — can run in parallel with Phase 21 (they touch different files).

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `pyproject.toml`: `name = "tyta"`, all other content unchanged
- [x] All install instructions updated: `pipx install tyta` (CLI), `pipx install "tyta[mcp]"` (MCP)
- [x] `mcpb/pyproject.toml`: dependency changed from `tyta-cli[mcp]` to `tyta[mcp]`
- [x] `mcpb/manifest.json`: `name` updated to `tyta`
- [x] `mcpb/server/main.py`: install command updated from `tyta-cli==` to `tyta==`
- [x] `README.md`: all `tyta-cli` references replaced with `tyta` (install commands, package name mentions)
- [x] `mcpb/README.md`: same
- [x] `.plans/master.md`, spec.md, workflow.md: package name updated in prose
- [x] All phase plan documents: any `tyta-cli` package name references updated
- [x] `CLAUDE.md` (not present)
- [x] No remaining `tyta-cli` package name references in any tracked file (GitHub URLs and runtime config paths `~/.config/tyta-cli/` are intentionally preserved)

## Task Breakdown
- [x] `pyproject.toml`: change `name = "tyta-cli"` to `name = "tyta"`
- [x] `mcpb/pyproject.toml`: change `tyta-cli[mcp]` to `tyta[mcp]`
- [x] `mcpb/manifest.json`: audit and update — changed `name` to `tyta`; GitHub URLs preserved (repo not renamed)
- [x] `mcpb/server/main.py`: change `tyta-cli==` to `tyta==` in pip install call
- [x] `README.md`: replace all `tyta-cli` package name references
- [x] `mcpb/README.md`: replace all `tyta-cli` package name references
- [x] `.plans/master.md` header and Overview section: update package name in prose
- [x] `.plans/spec.md`: update package name in prose
- [x] `.plans/workflow.md`: update any `tyta-cli` install/pypi references
- [x] Other plan docs: grep and fix
- [x] Run `grep -r "tyta-cli" .` to catch any remaining references
- [x] Run quality gates

## Progress Notes
- GitHub URLs (`https://github.com/Stopa/tyta-cli`) intentionally preserved throughout — repo is not being renamed (user will do that manually later).
- Runtime config paths (`~/.config/tyta-cli/auth.json`, `~/.config/tyta-cli/config.json`) intentionally preserved — those are filesystem paths defined in `core/auth.py` and `core/config.py`, not package name references. Changing them would be a breaking change for existing users and is out of scope for this rename.
- `tyta/mcp/server.py` error message `pip install tyta-cli[mcp]` updated to `pip install tyta[mcp]`.
- `tyta/core/__init__.py` and other module docstrings with `tyta-cli` updated to `tyta`.
- Phase plan docs that reference `tyta-cli` as the PyPI package name updated; historical PR links and GitHub URLs preserved.
- `poetry lock` regenerated after `pyproject.toml` name change.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/22-rename-to-tyta
- PR: https://github.com/Stopa/tyta-cli/pull/22
