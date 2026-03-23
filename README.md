# mytoyota-cli

A command-line interface for Toyota Connected Services (EU). Communicate with your Toyota vehicle
directly from the terminal or from automation scripts.

> **Note:** EU region only. Requires a Toyota Connected Services account.

## Install

```bash
pipx install mytoyota-cli
```

Or for development:

```bash
pipx install --editable .
```

## Quick Start

```bash
# Authenticate
toyota auth login

# Check auth status
toyota auth status

# List your vehicles
toyota vehicles list

# Set a default vehicle (so you don't need --vin on every command)
toyota vehicles use JTDKB3FU803012345

# Show vehicle status
toyota status
```

## Global Options

These options are accepted by every command:

| Option | Env Var | Default | Description |
|---|---|---|---|
| `--auth-file PATH` | `TOYOTA_AUTH_FILE` | `~/.config/mytoyota-cli/auth.json` | Path to auth token file |
| `--config-file PATH` | `TOYOTA_CONFIG_FILE` | `~/.config/mytoyota-cli/config.json` | Path to config file |
| `--debug` | — | off | Enable debug logs to stderr; show tracebacks on error |

## Environment Variables

| Variable | Description |
|---|---|
| `TOYOTA_USERNAME` | Toyota account email. Used for non-interactive login and headless re-auth. |
| `TOYOTA_PASSWORD` | Toyota account password. Used for non-interactive login and headless re-auth. |
| `TOYOTA_AUTH_FILE` | Override path to the auth token file. |
| `TOYOTA_CONFIG_FILE` | Override path to the config file. |
| `TOYOTA_VIN` | Default VIN for per-vehicle commands. Overridden by `--vin` flag; overrides config default. |

### Headless / CI environments

If `TOYOTA_USERNAME` and `TOYOTA_PASSWORD` are both set, the CLI will re-authenticate
automatically whenever tokens expire — no manual intervention needed.

```bash
export TOYOTA_USERNAME="user@example.com"
export TOYOTA_PASSWORD="secret"
toyota status   # re-auths silently if tokens have expired
```

## Commands

### Auth

```bash
toyota auth login       # Authenticate and save tokens
toyota auth logout      # Delete saved tokens
toyota auth status      # Show authentication state and token expiry
```

`toyota auth login` supports non-interactive mode via `TOYOTA_USERNAME` and `TOYOTA_PASSWORD`
environment variables.

### Vehicles

```bash
toyota vehicles list            # List all vehicles linked to the account
toyota vehicles use <VIN>       # Set the default VIN (validates against API)
```

### Status

```bash
toyota status [--vin VIN]
```

Returns dashboard (odometer, fuel level), location, lock status, and vehicle health.

### Electric

```bash
toyota electric status [--vin VIN]
toyota electric refresh [--vin VIN]     # Real-time refresh (warns about 12V drain)
toyota electric charge-now [--vin VIN]

toyota electric reserve-charge \
    --day MONDAY --start 07:00 [--end 08:00] [--charge-type startOnly|startEnd] \
    [--vin VIN]

toyota electric set-charging-time \
    --day MONDAY --start 07:00 [--end 08:00] [--charge-type startOnly|startEnd] \
    [--vin VIN]
```

`--day` accepts uppercase weekday names: `MONDAY`, `TUESDAY`, `WEDNESDAY`, `THURSDAY`, `FRIDAY`,
`SATURDAY`, `SUNDAY`.

`--start` / `--end` accept 24-hour time as `HH:MM` (e.g. `07:30`).

`--charge-type` defaults to `startOnly`; use `startEnd` when `--end` is provided.

### Climate

```bash
toyota climate status [--vin VIN]
toyota climate settings [--vin VIN]
toyota climate set [--temperature FLOAT] [--unit C|F] [--on | --off] [--vin VIN]
toyota climate on [--vin VIN]
toyota climate off [--vin VIN]
```

`toyota climate set` performs a read-modify-write: it fetches current settings, applies your
changes, and POSTs them back. All flags are optional; omitting `--on`/`--off` leaves the on/off
state unchanged.

### Trips

```bash
toyota trips list [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--routes] [--vin VIN]
toyota trips summary [--period day|week|month|year] [--vin VIN]
```

`trips list` defaults to the last 30 days. `--routes` includes per-trip route geometry.

`trips summary` defaults to the current month. Other periods:
- `day` — today only
- `week` — Monday through Sunday of the current week
- `month` — first to last day of the current month
- `year` — 1 January to 31 December of the current year

### Remote

All remote commands are fire-and-forget. The API acknowledges immediately; vehicle execution is
asynchronous.

```bash
toyota remote lock [--vin VIN]
toyota remote unlock [--vin VIN]
toyota remote horn [--vin VIN]
toyota remote find [--vin VIN]          # Flash lights + sound horn
toyota remote headlights on [--vin VIN]
toyota remote headlights off [--vin VIN]
toyota remote hazard on [--vin VIN]
toyota remote hazard off [--vin VIN]
```

## VIN Resolution

For all per-vehicle commands, the VIN is resolved in this order:

1. `--vin` flag on the command
2. `TOYOTA_VIN` environment variable
3. `default_vin` from config file (set via `toyota vehicles use <vin>`)
4. Auto-select if the account has exactly one vehicle (emits a warning)

## Output Format

All output is **JSON** printed to stdout. Scripts and LLMs always receive parseable output.

### Success

```json
{
  "ok": true,
  "warnings": [],
  "data": { ... }
}
```

### Success with warnings

```json
{
  "ok": true,
  "warnings": ["No default vehicle set, using only available vehicle: VIN XXXXXXX"],
  "data": { ... }
}
```

### Error

```json
{
  "ok": false,
  "error": {
    "code": "not_authenticated",
    "message": "Not authenticated. Run `toyota auth login`."
  }
}
```

### Error Codes

| Code | Meaning |
|---|---|
| `not_authenticated` | No token file found |
| `token_expired` | Tokens expired and refresh failed |
| `api_error` | Toyota API returned a non-2xx response |
| `vehicle_not_found` | Specified VIN not found in account |
| `no_vehicles` | Account has no linked vehicles |
| `invalid_config` | Config or token file is malformed |
| `invalid_input` | User-supplied input is invalid |
| `unknown_error` | Unexpected exception |

### Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `1` | Operational error (`ok: false`) |
| `2` | Usage error (bad arguments) |

## Debugging

Pass `--debug` to enable verbose logs on stderr and print tracebacks on error:

```bash
toyota --debug status
toyota --debug auth login
```

Logs go to **stderr**; JSON output always goes to **stdout**.

## License

MIT
