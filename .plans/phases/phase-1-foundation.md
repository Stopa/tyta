# Phase 1: Foundation — Implementation Plan

## Status
complete

## Overview
Bootstraps the entire project: git repository, packaging, pre-commit hooks, package skeleton,
auth business logic (`core/auth.py`, `core/config.py`, `core/envelope.py`), CLI entry point,
and tests. All subsequent phases depend on this foundation being complete.

## Dependencies
None — this is the first phase.

## Acceptance Criteria
All must be true before this phase is marked complete:
- [x] All quality gates pass (see Step 4 in master.md)
- [x] `toyota auth login` prompts for credentials and writes token file
- [x] `toyota auth login` works non-interactively when `TOYOTA_USERNAME`/`TOYOTA_PASSWORD` are set
- [x] `toyota auth status` shows expiry; `toyota auth logout` deletes token file
- [x] Token file is created with permissions `600`
- [x] All error paths emit valid JSON envelopes
- [x] `ruff check .` passes
- [x] `ruff format --check .` passes
- [x] `pytest --cov=mytoyota --cov-fail-under=80` passes (86.58% coverage, 68 tests)
- [x] `poetry build` succeeds

## Task Breakdown
- [x] `git init`, `git remote add origin`
- [x] `.gitignore`
- [x] `.plans/` committed
- [x] `.pre-commit-config.yaml` — ruff + codespell hooks
- [x] `pyproject.toml` with Poetry, entry point, all dependencies
- [x] Package skeleton: `mytoyota/`, `mytoyota/core/`, `mytoyota/cli/`, `tests/`
- [x] `core/envelope.py` — `ok()`, `error()` helpers
- [x] `core/auth.py` — full token lifecycle
- [x] `core/config.py` — config load/save, path resolution
- [x] `cli/main.py` — root Typer app, global callback, exception handler
- [x] `cli/auth.py` — `toyota auth login/logout/status`
- [x] Tests for `core/auth.py` and `core/config.py`

## Progress Notes
- Bootstrap exception applied: working directly in project root on `main` branch, no worktree
- Auth flow follows 3-step OAuth2 as documented in spec.md and confirmed via pytoyoda/controller.py
- HMAC: key=uuid, msg=CLIENT_VERSION (note: pytoyoda uses generate_hmac_sha256(msg, key) but the
  header spec says hmac_sha256(CLIENT_VERSION, uuid) with key=uuid — confirmed in controller.py
  the call is generate_hmac_sha256(CLIENT_VERSION, self._uuid) which maps to hmac(key=uuid, msg=CLIENT_VERSION)
- Token file permissions set to 0o600 after every write
- loguru default handler removed unconditionally in CLI callback

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: main
- PR: N/A (bootstrap exception)
