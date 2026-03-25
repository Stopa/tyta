# Phase 22: Rename Package `tyta-cli` → `tyta` — Implementation Plan

## Status
not started

## Overview
The package is named `tyta-cli` on PyPI but exposes a module named `tyta` and commands `tyta` /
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
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `pyproject.toml`: `name = "tyta"`, all other content unchanged
- [ ] All install instructions updated: `pipx install tyta` (CLI), `pipx install "tyta[mcp]"` (MCP)
- [ ] `mcpb/pyproject.toml`: dependency changed from `tyta-cli[mcp]` to `tyta[mcp]`
- [ ] `mcpb/manifest.json`: `name` / any references updated if present
- [ ] `mcpb/server/main.py`: install command updated from `tyta-cli==` to `tyta==`
- [ ] `README.md`: all `tyta-cli` references replaced with `tyta` (install commands, package name mentions)
- [ ] `mcpb/README.md`: same
- [ ] `.plans/master.md`, spec.md, workflow.md, review.md: package name updated in prose
- [ ] All phase plan documents: any `tyta-cli` package name references updated
- [ ] `CLAUDE.md` (if present): updated
- [ ] No remaining `tyta-cli` string in any tracked file except git history and phase plan Progress Notes referencing the old name

## Task Breakdown
- [ ] `pyproject.toml`: change `name = "tyta-cli"` to `name = "tyta"`
- [ ] `mcpb/pyproject.toml`: change `tyta-cli[mcp]` to `tyta[mcp]`
- [ ] `mcpb/manifest.json`: audit and update any `tyta-cli` references
- [ ] `mcpb/server/main.py`: change `tyta-cli==` to `tyta==` in pip install call
- [ ] `README.md`: replace all `tyta-cli` package name references
- [ ] `mcpb/README.md`: replace all `tyta-cli` package name references
- [ ] `.plans/master.md` header and Overview section: update package name in prose
- [ ] `.plans/spec.md`: update package name in prose
- [ ] `.plans/workflow.md`: update any `tyta-cli` install/pypi references
- [ ] Other plan docs: grep and fix
- [ ] Run `grep -r "tyta-cli" .` (excluding `.git/`) to catch any remaining references; fix them all
- [ ] Run quality gates

## Progress Notes

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/22-rename-to-tyta
- PR: (add when opened)
