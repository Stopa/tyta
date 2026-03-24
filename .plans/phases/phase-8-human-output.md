# Phase 8: Human-Readable Output — Implementation Plan

## Status
in progress

## Overview
Add human-readable rich output as the default rendering mode, with raw JSON envelope
via `--json` / `-j` flag. Errors always go to stderr in human mode. This phase adds a
`tyta/cli/render.py` module that owns all rich rendering via the `rich` library
(already available as a transitive dependency of `typer[all]`).

## Dependencies
- Phase 7 must be complete (phases/phase-7-cicd-publishing.md)

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (ruff check, ruff format, pytest ≥80% cov, poetry build, pre-commit)
- [ ] `--json` / `-j` global flag added and stored in `_state["json"]`
- [ ] Human mode is the default; JSON mode requires `--json` or `-j`
- [ ] `tyta/cli/render.py` created with `render_output` and `render_error`
- [ ] All per-command renderers implemented
- [ ] Warnings in human mode go to stderr (yellow), in JSON mode stay in envelope
- [ ] 12V battery warning renders as bold yellow Panel on stderr in human mode
- [ ] Errors in human mode go to stderr (red Panel); stdout receives nothing
- [ ] Unhandled exceptions always emit JSON envelope to stdout
- [ ] Null values render as `—` (em dash)
- [ ] All existing CLI tests updated to pass `--json` first arg
- [ ] `tests/test_render.py` added with unit tests for render.py
- [ ] `tests/test_cli_human_output.py` added with smoke tests (no `--json`)

## Task Breakdown
- [x] Create phase plan
- [ ] Create worktree and branch
- [ ] Add `--json` / `-j` flag to `@app.callback()` in `tyta/cli/main.py`
- [ ] Create `tyta/cli/render.py` with Console instances and dispatch logic
- [ ] Implement per-command renderers for all commands
- [ ] Update `_emit_and_exit` / `emit_output` / `emit_error` calls in all CLI modules to use render.py
- [ ] Update all existing CLI tests to add `--json` as first arg
- [ ] Write `tests/test_render.py`
- [ ] Write `tests/test_cli_human_output.py`
- [ ] Run all quality gates and fix any failures
- [ ] Push branch and open draft PR
- [ ] Convert PR to ready for review when all gates pass

## Progress Notes
- Phase 8 is independent — all prior phases are complete.
- `rich` is already available via `typer[all]`; no new runtime dependency needed.
- `core/` must remain free of any `rich` or CLI imports.
- The `render.py` module will use two `Console` instances: stdout and stderr.
- CLI modules will continue to call `_emit_and_exit` but now route through render.py.

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/8-human-output
- PR: (add when opened)
