# Phase 21: MCPB Windows Support — Implementation Plan

## Status
awaiting review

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
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `mcpb/server/main.py` uses platform-aware venv Python path:
  - Unix: `venv_dir / "bin" / "python"`
  - Windows: `venv_dir / "Scripts" / "python.exe"`
- [x] Exec strategy documented and implemented:
  - If `os.execv` is reliable on Windows for stdio MCP servers: use it on all platforms
  - Otherwise: use `subprocess.run` with forwarded stdin/stdout/stderr on Windows, `os.execv` on Unix
- [x] `manifest.json` `platforms` field reflects actual support:
  - Windows is supported: `["darwin", "win32", "linux"]` (already present in manifest)
- [x] `mcpb/README.md` documents Windows status clearly (supported)

## Task Breakdown
- [x] Research: does `os.execv` correctly forward stdio for an MCP server on Windows? — NO: on Windows `os.execv` spawns a child and exits the parent with code 0, disconnecting the stdio pipe. Use `subprocess.run` on Windows.
- [x] Update `mcpb/server/main.py` with platform-aware venv path and exec strategy
- [x] Update `manifest.json` platforms based on findings (already `["darwin", "win32", "linux"]`, no change needed)
- [x] Update `mcpb/README.md` with Windows support status and platform differences explanation
- [x] Run quality gates — all pass (490 tests, 80.49% coverage)

## Progress Notes

### Decision: subprocess.run on Windows

`os.execv` on Windows does not replace the process image. Instead, it spawns a child process and
exits the parent with code 0. This disconnects the stdio pipe that the MCP client (Claude Desktop)
is listening on, breaking MCP stdio transport.

The safe fallback is `subprocess.run(_mcp_cmd, check=False)` followed by `sys.exit(result.returncode)`.
This keeps the parent process alive with its stdio file descriptors connected until the MCP server
process terminates.

On Unix, `os.execv` continues to be used — it replaces the process image in-place, which is the
ideal behaviour for MCP stdio.

### Detection

Platform detection uses `sys.platform == "win32"` as recommended.

### manifest.json

The manifest already had `["darwin", "win32", "linux"]` as platforms. Since Windows is now
properly supported with the `subprocess.run` fallback, no change is needed.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/21-mcpb-windows
- PR: https://github.com/Stopa/tyta-cli/pull/21
