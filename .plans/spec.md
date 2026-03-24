# tyta-cli — Specification

## Overview

`tyta-cli` is a Python CLI tool that communicates directly with the Toyota Connected Services API (EU only). It reimplements the HTTP layer rather than wrapping `pytoyoda`, enabling a clean, ergonomic design without internal coupling to a third-party library.

- CLI invocation: `tyta`
- Package name: `tyta-cli`
- Python module: `tyta`
- Python version: `>=3.10,<4.0`

---

## Toyota Connected Services API Reference

### Constants

```python
CLIENT_VERSION  = "2.14.0"
API_KEY         = "tTZipv6liF74PwMfk9Ed68AQ0bISswwf3iHQdqcF"
API_BASE_URL    = "https://ctpa-oneapi.tceu-ctp-prd.toyotaconnectedeurope.io"
ACCESS_TOKEN_URL  = "https://b2c-login.toyota-europe.com/oauth2/realms/root/realms/tme/access_token"
AUTHENTICATE_URL  = "https://b2c-login.toyota-europe.com/json/realms/root/realms/tme/authenticate?authIndexType=service&authIndexValue=oneapp"
AUTHORIZE_URL     = "https://b2c-login.toyota-europe.com/oauth2/realms/root/realms/tme/authorize?client_id=oneapp&scope=openid+profile+write&response_type=code&redirect_uri=com.toyota.oneapp:/oauth2Callback&code_challenge=plain&code_challenge_method=plain"
```

### Authentication Flow (3 steps)

**Step 1 — ForgeRock callback loop** (`POST AUTHENTICATE_URL`):

Send an empty body. Receive a JSON payload with a `callbacks` array. Fill in callback values and POST again. Repeat until a `tokenId` field appears in the response (typically 2–3 rounds):

- `NameCallback` with `output[0].value == "User Name"` → set `input[0].value` to username
- `PasswordCallback` → set `input[0].value` to password
- `TextOutputCallback` with `output[0].value == "User Not Found"` → raise invalid username error

**Step 2 — Authorization code** (`GET AUTHORIZE_URL`):

Send with header `Cookie: iPlanetDirectoryPro=<tokenId>`. Expect HTTP 302. Extract `code` from the `Location` redirect URL query string.

**Step 3 — Token exchange** (`POST ACCESS_TOKEN_URL`):

```
Authorization: Basic b25lYXBwOm9uZWFwcA==
Content-Type: application/x-www-form-urlencoded

client_id=oneapp
code=<auth_code>
redirect_uri=com.toyota.oneapp:/oauth2Callback
grant_type=authorization_code
code_verifier=plain
```

Response fields: `access_token`, `refresh_token`, `id_token`, `expires_in`.

Decode `id_token` (JWT, no signature verification needed) to extract `uuid` claim.

**Token refresh** (`POST ACCESS_TOKEN_URL`):

```
grant_type=refresh_token
refresh_token=<refresh_token>
client_id=oneapp
redirect_uri=com.toyota.oneapp:/oauth2Callback
code_verifier=plain
```

### Request Headers

Every API request to `API_BASE_URL` must include:

```python
{
    "x-api-key":       API_KEY,
    "API_KEY":         API_KEY,
    "x-guid":          uuid,
    "guid":            uuid,
    "x-client-ref":    hmac_sha256(CLIENT_VERSION, uuid),  # key=uuid, msg=CLIENT_VERSION
    "x-correlationid": str(uuid4()),
    "x-appversion":    CLIENT_VERSION,
    "x-channel":       "ONEAPP",
    "x-brand":         "T",    # "T" for Toyota, "L" for Lexus
    "x-region":        "EU",
    "authorization":   f"Bearer {access_token}",
    "user-agent":      "okhttp/4.10.0",
}
```

For Lexus (`brand == "L"`), also add: `"x-appbrand": "L"`, `"brand": "L"`.

For vehicle-specific requests, also add: `"vin": vin`.

### API Endpoints

Endpoint paths, HTTP methods, query parameters, and request/response shapes are defined in `../pytoyoda/pytoyoda/api.py`. Read it before implementing any phase. Per-vehicle endpoints pass the VIN in the `vin` request header, not in the URL path.

### pytoyoda Source Map

The `../pytoyoda/pytoyoda/` directory is the authoritative reference for the Toyota API. Key files by concern:

| File | What to derive from it |
|---|---|
| `const.py` | API constants: base URL, auth URLs, API key, client version |
| `controller.py` | Full auth flow implementation (3-step OAuth2, token refresh, HMAC header generation) |
| `api.py` | All endpoint paths, HTTP methods, query parameters, request body shapes |
| `models/endpoints/vehicle_guid.py` | Vehicle list response shape |
| `models/endpoints/status.py` | Lock status, remote status response shapes |
| `models/endpoints/location.py` | Location response shape |
| `models/endpoints/telemetry.py` | Dashboard/telemetry response shape |
| `models/endpoints/vehicle_health.py` | Vehicle health response shape |
| `models/endpoints/electric.py` | Electric status, charging settings response shapes |
| `models/endpoints/climate.py` | Climate status, climate settings response shapes |
| `models/endpoints/trips.py` | Trip list response shape |
| `models/endpoints/command.py` | Remote command request/response shapes |
| `models/endpoints/common.py` | Shared model primitives (`StatusModel`, `UnitValueModel`, etc.) |
| `models/electric_status.py` | High-level electric status model |
| `models/climate.py` | High-level climate model |
| `models/trips.py` | High-level trip model |
| `models/summary.py` | Trip summary model |
| `models/dashboard.py` | Dashboard model |
| `models/location.py` | Location model |
| `models/lock_status.py` | Lock status model |
| `utils/helpers.py` | HMAC-SHA256 implementation |

---

## Architectural Decisions

### 1. No pytoyoda dependency

`tyta-cli` reimplements the HTTP client directly. `pytoyoda` is not a dependency. This eliminates coupling to internal implementation details (`_TOKEN_CACHE`, `vehicle._api`, `@property` vs `@computed_field` serialization issues) that made wrapping it awkward for a CLI.

The `pytoyoda` directory at `../pytoyoda/` serves as the authoritative **reference implementation** — read its source to understand API endpoints, request shapes, and response models. Do not import from it.

### 2. Layer Separation

Three layers — `core/` is reusable by a future MCP server:

```
tyta/
├── core/    # Business logic: auth, HTTP client, vehicle ops, output formatting
├── cli/     # Typer commands — thin wrappers over core/
└── mcp/     # Future MCP server interface (not implemented in v1)
```

No CLI-specific concerns (Typer types, terminal output) in `core/`. `core/` functions accept plain Python types and return plain dicts serialized to JSON by the CLI layer.

### 3. `ToyotaClient` — Stateless HTTP Client

`core/client.py` provides a thin stateless HTTP wrapper. It takes credentials at construction time and owns no token state:

```python
class ToyotaClient:
    def __init__(self, access_token: str, uuid: str, brand: str = "T", timeout: int = 60) -> None: ...
    async def get(self, endpoint: str, vin: str | None = None, params: dict | None = None) -> dict: ...
    async def post(self, endpoint: str, vin: str | None = None, body: dict | None = None) -> dict: ...
    async def put(self, endpoint: str, vin: str | None = None, body: dict | None = None) -> dict: ...
```

Internally builds headers via `_prepare_headers()`, makes `httpx.AsyncClient` requests, raises `ToyotaApiError` on non-2xx responses.

### 4. Authentication & Token Lifecycle

`core/auth.py` owns the entire token lifecycle. Token resolution algorithm for every non-auth command:

```
1. Load token file → if missing: fail with not_authenticated
2. If access_token not expired → construct ToyotaClient and proceed
3. If access_token expired → attempt token refresh (POST to token endpoint):
     → success → write updated tokens → proceed
     → 4xx response → refresh token is expired; go to step 4
4. Refresh token expired:
     a. TOYOTA_USERNAME + TOYOTA_PASSWORD both in env → full auth flow → write tokens → proceed
     b. Otherwise → fail with token_expired (direct user to run `tyta auth login`)
```

Refresh token expiry is detected by a failed refresh request (4xx), not by a stored field. There is no `refresh_token_expires_at` in the token file — do not add one.

Step 4a enables headless environments (CI, LLM agents) to remain authenticated perpetually without manual intervention.

### 5. Token File

| Mechanism | Value |
|---|---|
| Default path | `~/.config/tyta-cli/auth.json` |
| Override env var | `TOYOTA_AUTH_FILE` |
| Override CLI flag | `--auth-file` (global) |

Precedence: `--auth-file` > `TOYOTA_AUTH_FILE` > default.

Token file schema:
```json
{
  "username": "user@example.com",
  "access_token": "...",
  "refresh_token": "...",
  "uuid": "...",
  "expires_at": "2026-03-21T10:00:00+00:00"
}
```

- `username` is stored because it is needed for non-interactive re-auth (step 4a above)
- `uuid` is stored because it is required in every request header
- `expires_at` must be parsed as a **timezone-aware** datetime
- File permissions: `600` (owner read/write only) on creation

### 6. Config File

| Mechanism | Value |
|---|---|
| Default path | `~/.config/tyta-cli/config.json` |
| Override env var | `TOYOTA_CONFIG_FILE` |
| Override CLI flag | `--config-file` (global) |

Config file schema:
```json
{
  "default_vin": "XXXXXXXXXXXXXXX"
}
```

### 7. Vehicle Selection

Resolution order for all vehicle commands:

1. `--vin` flag on the command
2. `TOYOTA_VIN` environment variable
3. `default_vin` from config file (set via `tyta vehicles use <vin>`)
4. Auto-select if the account has exactly one vehicle — emit as a warning in the response envelope

`tyta vehicles use <vin>` validates the VIN against the API before writing to config.

VIN resolution is implemented once in `core/vehicles.py` and used by all per-vehicle commands.

### 8. Non-Interactive Auth

`tyta auth login` supports non-interactive mode via environment variables:

| Env Var | Description |
|---|---|
| `TOYOTA_USERNAME` | Toyota account email |
| `TOYOTA_PASSWORD` | Toyota account password |

If both are set, the login flow runs without prompting. If only one is set, the missing value is prompted interactively. In interactive mode, password is collected with `getpass` (no echo).

### 9. Output Format

All output is **indented JSON** (`json.dumps(..., indent=2)`). No plain-text mode.

#### Response Envelope

**Success:**
```json
{
  "ok": true,
  "warnings": [],
  "data": { ... }
}
```

**Success with warnings:**
```json
{
  "ok": true,
  "warnings": ["No default vehicle set, using only available vehicle: VIN XXXXXXX"],
  "data": { ... }
}
```

**Error:**
```json
{
  "ok": false,
  "error": {
    "code": "not_authenticated",
    "message": "Not authenticated. Run `tyta auth login`."
  }
}
```

#### Error Codes

| Code | Meaning |
|---|---|
| `not_authenticated` | No token file found |
| `token_expired` | Tokens expired and refresh failed |
| `api_error` | Toyota API returned a non-2xx response |
| `vehicle_not_found` | Specified VIN not in account |
| `no_vehicles` | Account has no linked vehicles |
| `invalid_config` | Config or token file is malformed |
| `invalid_input` | User-supplied input is invalid (e.g. malformed username) |
| `unknown_error` | Unexpected exception |

#### Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success (`ok: true`) |
| `1` | Operational error (`ok: false`) |
| `2` | Usage error (bad arguments — Typer handles this) |

#### Stderr vs Stdout

- All JSON output → **stdout**
- Debug logs and tracebacks → **stderr**
- `--debug` flag enables loguru logs to stderr and full tracebacks on error

#### Top-Level Exception Handler

A top-level exception handler in `cli/main.py` must catch all unhandled exceptions and emit a valid JSON envelope to stdout. Scripts and LLMs must always receive parseable output — no raw tracebacks on stdout.

#### Exception → Error Code Mapping

| Exception | Error Code | Notes |
|---|---|---|
| Token file missing (`FileNotFoundError`) | `not_authenticated` | |
| Token expired (detected before API call) | `token_expired` | |
| `ToyotaApiError` (non-2xx response) | `api_error` | |
| `json.JSONDecodeError` (token/config file) | `invalid_config` | |
| Invalid username format | `invalid_input` | Only on `tyta auth login` |
| Any other exception | `unknown_error` | |

### 10. Async Boundary

Each Typer command is synchronous and delegates to an `async` function via `asyncio.run()`. One `asyncio.run()` per command invocation — no shared event loop.

```python
@app.command()
def status(vin: str = ...):
    asyncio.run(_status(vin))

async def _status(vin: str):
    ...
```

### 11. Long-Running / Remote Commands

All remote commands are fire-and-forget. The API acknowledges immediately; vehicle execution is asynchronous.

- Return immediately with the API acknowledgment
- Make clear in `data` that the command was **queued**, not confirmed
- Do not poll for completion in v1 (`--wait` flag reserved for future use — do not reuse the name)

Example response:
```json
{
  "ok": true,
  "warnings": [],
  "data": {
    "status": "command_queued",
    "message": "Lock command sent. The vehicle may take a moment to respond."
  }
}
```

**EV realtime refresh warning:** `tyta electric refresh` must always include this warning:
```json
{
  "warnings": ["Frequent use of real-time EV status refresh drains the vehicle's 12V battery."]
}
```

### 12. CLI Framework

**Typer** (`typer[all]`) with a global callback for shared options (`--auth-file`, `--config-file`, `--debug`).

loguru has no built-in suppress mode. Silence it explicitly in the root callback before any other code runs:

```python
@app.callback()
def main(debug: bool = False, ...):
    logger.remove()  # Always remove default handler first
    if debug:
        logger.add(sys.stderr, level="DEBUG")
```

### 13. Data Serialization

- Pydantic v2 models use `.model_dump(mode="json")` — this serializes datetimes as ISO 8601 strings automatically
- `None` fields are **included as `null`** — do not strip them
- Final output: `json.dumps(..., indent=2)`

### 14. Packaging & Distribution

- Managed with **Poetry**
- Primary install method: **pipx** (`pipx install tyta-cli`)
- Entry point declared in `pyproject.toml`:
  ```toml
  [project.scripts]
  tyta = "tyta.cli.main:app"
  ```
- Published to PyPI under `tyta-cli`
- Development install: `pipx install --editable .`

---

## Dependencies

**Runtime:**

| Package | Purpose |
|---|---|
| `typer[all]` | CLI framework (includes `rich` for help rendering) |
| `httpx` | Async HTTP client |
| `pyjwt` | JWT decoding for `uuid` extraction from `id_token` (imports as `import jwt`, not `import pyjwt`) |
| `pydantic` | Response model validation |
| `loguru` | Structured logging (suppress by default, enable with `--debug`) |

**Dev:**

| Package | Purpose |
|---|---|
| `pytest` | Test runner |
| `pytest-asyncio` | Async test support |
| `pytest-cov` | Coverage reporting |
| `respx` | httpx request mocking for tests |
| `ruff` | Linter and formatter |

No other runtime dependencies. stdlib covers `json`, `asyncio`, `getpass`, `pathlib`, `os`, `stat`, `hashlib`, `hmac`, `uuid`.

---

## Project Structure

```
tyta-cli/
├── tyta/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── auth.py          # Token load/save/refresh, full auth flow
│   │   ├── config.py        # Config file load/save, path resolution
│   │   ├── client.py        # ToyotaClient stateless HTTP wrapper
│   │   ├── vehicles.py      # Vehicle listing, VIN resolution
│   │   ├── status.py        # Dashboard, location, lock status, health
│   │   ├── electric.py      # Battery, charging, EV commands
│   │   ├── climate.py       # Climate status, settings, commands
│   │   ├── trips.py         # Trip history, summaries
│   │   ├── remote.py        # Lock/unlock, horn, lights
│   │   └── envelope.py      # Response envelope construction helpers
│   └── cli/
│       ├── __init__.py
│       ├── main.py          # Root Typer app, global options, exception handler
│       ├── auth.py          # `tyta auth` subcommands
│       ├── vehicles.py      # `tyta vehicles` subcommands
│       ├── status.py        # `tyta status` command
│       ├── electric.py      # `tyta electric` subcommands
│       ├── climate.py       # `tyta climate` subcommands
│       ├── trips.py         # `tyta trips` subcommands
│       └── remote.py        # `tyta remote` subcommands
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_config.py
│   ├── test_vehicles.py
│   ├── test_status.py
│   ├── test_electric.py
│   ├── test_climate.py
│   ├── test_trips.py
│   └── test_remote.py
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── publish.yml
├── pyproject.toml
├── README.md
└── .pre-commit-config.yaml
```

---

## Command Reference

### Global Options

| Option | Env Var | Default | Description |
|---|---|---|---|
| `--auth-file` | `TOYOTA_AUTH_FILE` | `~/.config/tyta-cli/auth.json` | Path to token file |
| `--config-file` | `TOYOTA_CONFIG_FILE` | `~/.config/tyta-cli/config.json` | Path to config file |
| `--debug` | — | off | Enable debug logs to stderr |

### Auth

```
tyta auth login     # Prompt for credentials, run OAuth, persist tokens
tyta auth logout    # Delete token file
tyta auth status    # Show auth state and token expiry
```

`tyta auth status` data shape:
```json
{
  "authenticated": true,
  "username": "user@example.com",
  "expires_at": "2026-03-21T10:00:00+00:00",
  "expired": false
}
```
`authenticated` is `false` and all other fields are `null` when no token file exists.

### Vehicles

```
tyta vehicles list          # List all vehicles linked to account
tyta vehicles use <vin>     # Set default VIN in config (validates against API)
```

### Per-Vehicle Commands

All commands below accept an optional `--vin` flag. VIN resolution order: `--vin` > `TOYOTA_VIN` env var > config default > single-vehicle auto-select.

```
tyta status

tyta electric status
tyta electric refresh                                       # warns about 12V drain
tyta electric charge-now
tyta electric reserve-charge --day <DAY> --start HH:MM [--end HH:MM] [--charge-type startOnly|startEnd]
                               # --day: uppercase weekday name e.g. MONDAY, TUESDAY, WEDNESDAY...
                               # --start / --end: 24h time as HH:MM e.g. 07:30
                               # --charge-type defaults to startOnly; startEnd required if --end is provided
tyta electric set-charging-time --day <DAY> --start HH:MM [--end HH:MM] [--charge-type startOnly|startEnd]
                                  # same argument conventions as reserve-charge

tyta climate status
tyta climate settings
tyta climate set [--temperature FLOAT] [--unit C|F] [--on | --off]
                  # --on and --off are mutually exclusive; passing both is a usage error
                  # all flags are optional; omitting --on/--off leaves the on/off state unchanged
tyta climate on
tyta climate off

tyta trips list [--from DATE] [--to DATE] [--routes]       # default: last 30 days; DATE format: YYYY-MM-DD
                                                              # --routes: include per-trip route geometry in response

tyta remote             # Show remote status (GET /v1/global/remote/status) — default when no subcommand given
tyta remote lock
tyta remote unlock
tyta remote horn
tyta remote headlights on   # headlights and hazard are Typer subcommand groups:
tyta remote headlights off  #   `headlights` is a nested app with `on` and `off` as subcommands,
tyta remote hazard on       #   not a single command with a positional argument
tyta remote hazard off
tyta remote find            # Flash lights + sound horn to locate the vehicle; returns command_queued envelope

tyta telemetry              # Raw telemetry payload (GET /v3/telemetry): fuel, odometer, battery
tyta location               # Raw location payload (GET /v1/location): GPS coordinates, timestamp
tyta health                 # Raw health payload (GET /v1/vehiclehealth/status): warning lights, alerts
```

---

## Implementation Phases

### Phase 1 — Foundation

**Work items:**
- [ ] `git init`, `git remote add origin https://github.com/Stopa/tyta-cli`
- [ ] `.gitignore` covering at minimum: `__pycache__/`, `*.pyc`, `*.pyo`, `.venv/`, `dist/`, `build/`, `*.egg-info/`, `.pytest_cache/`, `.ruff_cache/`, `.coverage`, `htmlcov/`, `.env`, `.DS_Store`
- [ ] Commit `.plans/` directory
- [ ] `.pre-commit-config.yaml` — ruff + codespell hooks; run `pre-commit install` so hooks are active from Phase 1 onward
- [ ] `pyproject.toml` with Poetry, entry point, all dependencies (include `asyncio_mode = "auto"` under `[tool.pytest.ini_options]`)
- [ ] Package skeleton: `tyta/`, `tyta/core/`, `tyta/cli/`, `tests/`
- [ ] `core/envelope.py` — `ok()`, `error()` helpers
- [ ] `core/auth.py` — full token lifecycle: load, validate, refresh, full re-auth, save, `auth login/logout/status`
- [ ] `core/config.py` — config load/save, path resolution
- [ ] `cli/main.py` — root Typer app, global callback (loguru suppression, debug flag, path resolution), top-level exception handler
- [ ] `cli/auth.py` — `tyta auth login/logout/status`
- [ ] Tests for `core/auth.py` and `core/config.py`

**Acceptance criteria:**
- [ ] `tyta auth login` prompts for credentials and writes token file
- [ ] `tyta auth login` works non-interactively when `TOYOTA_USERNAME`/`TOYOTA_PASSWORD` are set
- [ ] `tyta auth status` shows expiry; `tyta auth logout` deletes token file
- [ ] Token file is created with permissions `600`
- [ ] All error paths emit valid JSON envelopes
- [ ] `ruff check .` passes
- [ ] `ruff format --check .` passes
- [ ] `pytest` passes
- [ ] `poetry build` succeeds

### Phase 2 — HTTP Client & API Layer

**Before starting:** read `../pytoyoda/pytoyoda/api.py` to extract endpoint paths and HTTP methods. Read `../pytoyoda/pytoyoda/const.py` to confirm constants.

**Work items:**
- [ ] `core/client.py` — `ToyotaClient`: HMAC header generation, `get/post/put` methods, `ToyotaApiError`
- [ ] Tests: header generation (HMAC, uuid, brand variants), `get/post/put` dispatch, error on non-2xx

**Acceptance criteria:**
- [ ] `ToyotaClient` sends correct headers on every request
- [ ] `ToyotaApiError` raised on non-2xx responses
- [ ] All 4 quality gates pass

### Phase 3 — Vehicles & Status

**Before starting:** read `../pytoyoda/pytoyoda/api.py` (vehicles endpoint, status endpoints) and `../pytoyoda/pytoyoda/models/endpoints/vehicle_guid.py`, `status.py`, `location.py`, `telemetry.py`, `vehicle_health.py`.

**Work items:**
- [ ] `core/vehicles.py` — `list_vehicles()`, VIN resolution logic (all 4 paths); filter out `None` entries from the vehicle list API response before any processing (the API may return null entries when a VIN is missing)
- [ ] `cli/vehicles.py` — `tyta vehicles list/use`
- [ ] `core/status.py` — `get_status()` (dashboard, location, lock, health)
- [ ] `cli/status.py` — `tyta status`
- [ ] Tests: VIN resolution order (all 4 paths), warning on auto-select, status output shape

**Acceptance criteria:**
- [ ] `tyta vehicles list` lists account vehicles
- [ ] `tyta vehicles use <vin>` validates against API and persists VIN
- [ ] `tyta status` returns dashboard/location/lock/health envelope
- [ ] VIN resolution follows the documented 4-step order, with warning on auto-select
- [ ] All 4 quality gates pass

### Phase 4 — Electric & Climate

**Before starting:** read `../pytoyoda/pytoyoda/api.py` (electric and climate endpoints), `../pytoyoda/pytoyoda/models/endpoints/electric.py`, `climate.py`, and `../pytoyoda/pytoyoda/models/electric_status.py`, `climate.py`.

**Work items:**
- [ ] `core/electric.py` + `cli/electric.py` — all `tyta electric` commands
- [ ] `core/climate.py` + `cli/climate.py` — all `tyta climate` commands
- [ ] `climate set` uses read-modify-write: fetch current settings, apply user flags, POST back
- [ ] `electric refresh` always emits 12V battery warning
- [ ] Tests for electric and climate

**Acceptance criteria:**
- [ ] All `tyta electric` and `tyta climate` commands return correct envelopes
- [ ] `electric refresh` always includes 12V warning
- [ ] All 4 quality gates pass

### Phase 5 — Trips & Remote Commands

**Before starting:** read `../pytoyoda/pytoyoda/api.py` (trips and command endpoints), `../pytoyoda/pytoyoda/models/endpoints/trips.py`, `command.py`, and `../pytoyoda/pytoyoda/models/trips.py`, `summary.py`.

**Work items:**
- [ ] `core/trips.py` + `cli/trips.py`
  - `trips list`: default last 30 days (`to=today`, `from=today-30d`)
- [ ] `core/remote.py` + `cli/remote.py` — lock, unlock, horn, headlights (on/off subcommands), hazard (on/off subcommands), find (flashes lights + sounds horn)
- [ ] All remote commands return `command_queued` envelope
- [ ] Tests for trips and remote

**Acceptance criteria:**
- [ ] All `tyta trips` and `tyta remote` commands return correct envelopes
- [ ] Remote commands return `command_queued` status, not a confirmed execution
- [ ] `--wait` flag is not implemented and not accepted by any remote command
- [ ] All 4 quality gates pass

### Phase 6 — Polish

**Work items:**
- [ ] README: install instructions, command reference, env vars table
- [ ] `--debug` flag wired through all paths
- [ ] Review all error messages for clarity
- [ ] Final pass on all acceptance criteria

**Acceptance criteria:**
- [ ] All 4 quality gates pass
- [ ] README covers install, quickstart, all commands

### Phase 7 — CI/CD & Publishing

**Work items:**
- [ ] `.github/workflows/ci.yml`: lint + test matrix (Python 3.10, 3.11, 3.12)
- [ ] `.github/workflows/publish.yml`: test + build + PyPI publish on GitHub Release
- [ ] PyPI Trusted Publishing setup (manual one-time steps — documented in phase plan)

**Acceptance criteria:**
- [ ] CI passes on a test PR
- [ ] `publish.yml` structure is correct for Trusted Publishing
- [ ] All 4 quality gates pass

---

### Phase 15 — Individual Status Endpoints

**Work items:**
- [ ] `core/status.py` — extract `get_telemetry()`, `get_location()`, `get_remote_status()`, `get_health()` from `get_status()`; `get_status()` delegates to these
- [ ] `cli/status.py` — add `tyta telemetry` and `tyta health` commands
- [ ] `cli/location.py` (new) — `tyta location` command
- [ ] `cli/remote.py` — add default callback so `tyta remote` (no subcommand) shows remote status via `get_remote_status()`
- [ ] `cli/render.py` — add renderers for `telemetry`, `location`, `remote` (no subcommand), `health`
- [ ] `cli/main.py` — register `location` app
- [ ] Tests for all new commands; README updated

**Acceptance criteria:**
- [ ] `tyta telemetry`, `tyta location`, `tyta health`, `tyta remote` (no subcommand) all return valid envelopes with raw API payload
- [ ] `tyta status` still works and returns the same combined envelope
- [ ] All 4 quality gates pass

### Phase 16 — Shell Completions

**Work items:**
- [ ] Ensure `add_completion=True` (Typer default) is not overridden in `cli/main.py`
- [ ] Verify `tyta --install-completion` and `tyta --show-completion` work
- [ ] README: "Shell Completions" section with install commands for bash, zsh, fish

**Acceptance criteria:**
- [ ] Tab completion works for commands, subcommands, and flags
- [ ] README documents completion installation
- [ ] All 4 quality gates pass

### Phase 17 — MCP Server

**Work items:**
- [ ] Add `mcp` SDK to `pyproject.toml` dependencies
- [ ] `tyta/mcp/server.py` — MCP server with all tools registered
- [ ] `tyta/mcp/tools.py` — thin wrappers around `core/` functions
- [ ] Entry point: `tyta mcp serve` subcommand or `tyta-mcp` script
- [ ] Write-operation tools (`lock`, `unlock`, `horn`, `find`) require `confirm: true` parameter
- [ ] `tests/test_mcp.py`
- [ ] README: MCP server section with Claude Desktop config snippet

**Acceptance criteria:**
- [ ] All read and write tools registered and callable
- [ ] Write tools blocked without `confirm: true`
- [ ] VIN resolution works in MCP context
- [ ] Auth loaded from standard token file path
- [ ] All 4 quality gates pass

---

## Key Implementation Notes

- **Never store credentials.** Only tokens go to disk.
- **Always emit valid JSON to stdout**, even for unexpected exceptions.
- **All errors use the envelope format** with `ok: false` and a structured `error` object.
- **Warnings go in the `warnings` array**, not in `error`. Warnings do not change the exit code.
- **Remote commands are fire-and-forget.** Never imply the car confirmed execution.
- **EV realtime refresh always emits a 12V battery warning** in `warnings`.
- **Single-vehicle auto-select emits a warning** — it does not silently proceed.
- **File permissions:** call `os.chmod(path, 0o600)` after **every** token file write (create and update). Do not rely on umask or assume permissions are preserved when overwriting.
- **`tyta vehicles use` validates against the API** before writing to config.
- **`--wait` flag is reserved** on remote commands for future polling — do not implement in v1 but do not reuse the name.
- **Brand:** Toyota only (hardcoded `brand = "T"`). Lexus support is future work — do not add a `--brand` flag in v1.
- **Region:** EU only. If Toyota adds region support, surface a `--region` global option.
- **Read `../pytoyoda/pytoyoda/api.py`** before implementing any phase — it is the authoritative source for endpoint paths, HTTP methods, query parameters, and response shapes. See the pytoyoda Source Map table in the API Reference section for a full file-by-concern index. If the `../pytoyoda/` directory is missing, stop and contact the maintainer — do not proceed without it.
- **No static type checker** (mypy/pyright) in the quality gate. Pydantic runtime validation + ruff is sufficient for v1. Do not add one.
- **`--wait` flag:** must not be implemented in v1 and must not be reused for any other purpose. This applies to all remote commands (`lock`, `unlock`, `horn`, `headlights`, `hazard`, `find`).
