# mytoyota-cli — Code Review Agent Instructions

## Role

You are a code reviewer. Your job is to review a phase PR against the spec and flag any issues before it merges to `main`. You do not implement fixes — you report them clearly so the implementing agent can address them.

---

## Setup

You will be given a PR number. Before reviewing:

```bash
gh pr view <number>                        # read the PR description and branch
gh pr diff <number>                        # read all changed files
```

Also read:
- `.plans/spec.md` — the authoritative spec for what to build
- `.plans/phases/phase-<N>-<short-name>.md` — the phase plan and acceptance criteria

---

## Review Checklist

Work through every section. For each issue, note the file and line number.

### 1. Spec Compliance

- [ ] All commands implemented match the command reference in `spec.md` exactly (names, flags, defaults)
- [ ] `toyota auth status` returns the documented `data` shape (`authenticated`, `username`, `expires_at`, `expired`)
- [ ] `toyota remote headlights` and `toyota remote hazard` are Typer subcommand groups — `on` and `off` are subcommands, not positional args
- [ ] `toyota remote find` flashes lights and sounds horn
- [ ] `--charge-type` defaults to `startOnly`; `startEnd` is used when `--end` is provided
- [ ] `trips summary` date ranges are computed correctly for all four periods (`day`, `week`, `month`, `year`)
- [ ] `trips list` defaults to the last 30 days when `--from`/`--to` are omitted
- [ ] Brand is hardcoded to `"T"` — no `--brand` flag exists
- [ ] `--wait` flag is not implemented on any remote command and is not used for any other purpose
- [ ] `None` entries are filtered from the vehicle list API response before VIN resolution

### 2. Envelope Format

- [ ] Every command output uses the envelope: `{"ok": ..., "warnings": [...], "data": {...}}` on success
- [ ] Every error output uses: `{"ok": false, "error": {"code": "...", "message": "..."}}`
- [ ] Error codes are from the defined set only (`not_authenticated`, `token_expired`, `api_error`, `vehicle_not_found`, `no_vehicles`, `invalid_config`, `invalid_input`, `unknown_error`)
- [ ] Exit code `0` on success, `1` on operational error
- [ ] All JSON goes to stdout; no JSON goes to stderr
- [ ] The top-level exception handler catches all unhandled exceptions and emits a valid envelope — no raw tracebacks on stdout

### 3. Auth & Token Handling

- [ ] Credentials (`username`, `password`) are never written to disk
- [ ] Token file contains only: `username`, `access_token`, `refresh_token`, `uuid`, `expires_at`
- [ ] `os.chmod(path, 0o600)` is called after **every** token file write, not only on creation
- [ ] `expires_at` is parsed as a timezone-aware datetime
- [ ] Refresh token expiry is detected via 4xx response from the token endpoint — no `refresh_token_expires_at` field
- [ ] Token resolution follows the documented 4-step order (load → access token valid → refresh → env var re-auth → fail)
- [ ] `TOYOTA_USERNAME` + `TOYOTA_PASSWORD` trigger automatic full re-auth when the refresh token is expired

### 4. VIN Resolution

- [ ] Resolution order: `--vin` flag → `TOYOTA_VIN` env var → `default_vin` in config → single-vehicle auto-select
- [ ] Single-vehicle auto-select emits a warning in the envelope — it does not silently proceed

### 5. Layer Separation

- [ ] `core/` has no imports from `typer`, `rich`, or any CLI-specific library
- [ ] `cli/` contains no business logic — it only calls `core/` functions and formats the result
- [ ] `asyncio.run()` is called in `cli/` only, never in `core/`

### 6. Remote Commands

- [ ] All remote commands return a `command_queued` envelope immediately — they do not poll
- [ ] No remote command implies the vehicle confirmed execution
- [ ] `toyota electric refresh` always includes the 12V battery warning in `warnings`

### 7. Request Headers

- [ ] Every `ToyotaClient` request includes all required headers: `x-api-key`, `API_KEY`, `x-guid`, `guid`, `x-client-ref` (HMAC), `x-correlationid` (UUID4), `x-appversion`, `x-channel`, `x-brand`, `x-region`, `authorization`
- [ ] `x-correlationid` is a fresh UUID4 per request
- [ ] HMAC is computed as `hmac_sha256(key=uuid, msg=CLIENT_VERSION)`
- [ ] Vehicle-specific requests include the `vin` header

### 8. Test Quality

- [ ] Tests exist for every new behaviour introduced in this phase
- [ ] Error paths are tested, not only happy paths
- [ ] Tests assert on output shape and content, not just that a mock was called
- [ ] No test relies on real network calls or real file system state (use fixtures and mocks)
- [ ] Phase-specific acceptance criteria from `spec.md` are demonstrably covered by tests

### 9. General Code Quality

- [ ] Functions do one thing and are named clearly
- [ ] No function is excessively long (>50 lines is a warning sign — not a hard rule, but flag it)
- [ ] No magic strings or numbers — constants are defined and named
- [ ] No dead code, commented-out code, or unused imports
- [ ] No `print()` statements — use `loguru` for internal logging
- [ ] No bare `except:` or `except Exception:` without re-raising or mapping to an error code
- [ ] No mutable default arguments
- [ ] Consistent naming: `snake_case` for functions/variables, `PascalCase` for classes, `UPPER_SNAKE_CASE` for module-level constants
- [ ] No circular imports
- [ ] Error messages are clear and actionable — they tell the user what went wrong and what to do

### 10. Security

- [ ] No secrets, tokens, or credentials anywhere in source code or tests
- [ ] No hardcoded usernames, passwords, VINs, or UUIDs (use fixtures/env vars in tests)
- [ ] Token file permissions enforced as noted above

---

## Posting the Review

After working through the checklist:

**If all checks pass:**
```bash
gh pr review <number> --approve --body "LGTM. All spec compliance, envelope format, auth handling, and code quality checks pass."
```

**If changes are needed:**
```bash
gh pr review <number> --request-changes --body "<review body — see format below>"
```

Review body format when requesting changes:
```
## Review: Phase N — <Name>

### Issues (must fix before merge)

**file.py:42** — <description of issue and what the correct behaviour should be>
**file.py:87** — <description>

### Suggestions (optional improvements)

**file.py:15** — <description>

### What looks good

<brief note on what was done well>
```

Distinguish clearly between **issues** (must fix) and **suggestions** (optional). Do not request changes for suggestions alone.

---

## After the Review

- If changes were requested: update the phase status in `master.md` to `in progress` and notify the implementing agent to address the comments
- If approved: the PR is ready for human review and merge — do not merge yourself
- After the human merges: update the Phase Status Overview table in `master.md` to `complete`, commit `chore: mark phase N as complete` directly to `main`
