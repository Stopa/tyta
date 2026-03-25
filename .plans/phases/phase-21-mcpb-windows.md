# Phase 21: MCPB Windows Support — Implementation Plan

## Status
not started

## Overview
The MCPB bootstrap (`mcpb/server/main.py`) uses Unix-only paths (`bin/python`) and `os.execv`,
which behave differently on Windows. This phase adds platform detection so the bundle works on
Windows, and documents the support status honestly.

If a clean solution is found: implement it and mark Windows as supported.
If the stdio/execv behaviour is unreliable on Windows: implement best-effort path detection,
document as "experimental / untested" in README and manifest, and restrict the manifest platform
list to `darwin` and `linux` until verified.

## Dependencies
- Phase 19 must be complete (link: phases/phase-19-mcpb-auto-update.md) — both phases touch `mcpb/server/main.py`; sequential to avoid merge conflicts

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `mcpb/server/main.py` uses platform-aware venv Python path:
  - Unix: `venv_dir / "bin" / "python"`
  - Windows: `venv_dir / "Scripts" / "python.exe"`
- [ ] Exec strategy documented and implemented:
  - If `os.execv` is reliable on Windows for stdio MCP servers: use it on all platforms
  - Otherwise: use `subprocess.run` with forwarded stdin/stdout/stderr on Windows, `os.execv` on Unix
- [ ] `manifest.json` `platforms` field reflects actual support:
  - If Windows is verified working: `["darwin", "win32", "linux"]`
  - If untested: `["darwin", "linux"]` with a note in README
- [ ] `mcpb/README.md` and main `README.md` document Windows status clearly (supported / experimental / not supported)

## Task Breakdown
- [ ] Research: does `os.execv` correctly forward stdio for an MCP server on Windows? Check Python docs. If uncertain, use `subprocess.run` on Windows.
- [ ] Update `mcpb/server/main.py` with platform-aware venv path and exec strategy
- [ ] Update `manifest.json` platforms based on findings
- [ ] Update `mcpb/README.md` and main `README.md` with Windows support status
- [ ] Run quality gates

## Progress Notes

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/21-mcpb-windows
- PR: (add when opened)
