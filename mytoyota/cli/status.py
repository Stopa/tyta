"""toyota status command."""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Annotated

import typer

from mytoyota.core import auth as core_auth
from mytoyota.core import envelope as env
from mytoyota.core import status as core_status
from mytoyota.core import vehicles as core_vehicles
from mytoyota.core.client import ToyotaApiError, ToyotaClient

app = typer.Typer(
    name="status",
    help="Show vehicle status.",
    no_args_is_help=False,
    invoke_without_command=True,
)


def _get_state() -> dict:
    from mytoyota.cli.main import _get_state as _gs

    return _gs()


def _emit_and_exit(data: dict, exit_code: int = 0) -> None:
    print(json.dumps(data, indent=2))
    sys.exit(exit_code)


@app.callback(invoke_without_command=True)
def status_command(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle to query.", show_default=False),
    ] = None,
) -> None:
    """Show dashboard, location, lock status, and health for a vehicle."""
    asyncio.run(_status(vin))


async def _status(vin_flag: str | None) -> None:
    state = _get_state()
    debug = state.get("debug", False)
    auth_path = core_auth.get_auth_path(state.get("auth_file"))
    config_path = state.get("config_file")

    try:
        token_data = await core_auth.get_valid_token(auth_path)
    except core_auth.NotAuthenticatedError as exc:
        _emit_and_exit(env.error(exc.code, exc.message), exit_code=1)
        return
    except core_auth.TokenExpiredError as exc:
        _emit_and_exit(env.error(exc.code, exc.message), exit_code=1)
        return
    except json.JSONDecodeError:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error("invalid_config", "Token file is malformed JSON."), exit_code=1)
        return

    client = ToyotaClient(
        access_token=token_data["access_token"],
        uuid=token_data["uuid"],
    )

    try:
        vin, warnings = await core_vehicles.resolve_vin(
            client, vin_flag=vin_flag, config_path=config_path
        )
    except core_vehicles.NoVehiclesError as exc:
        _emit_and_exit(env.error(exc.code, exc.message), exit_code=1)
        return
    except core_vehicles.VehicleNotFoundError as exc:
        _emit_and_exit(env.error(exc.code, exc.message), exit_code=1)
        return
    except ToyotaApiError as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error("api_error", f"Toyota API error: {exc.message}"), exit_code=1)
        return

    try:
        status_data = await core_status.get_status(client, vin)
    except ToyotaApiError as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error("api_error", f"Toyota API error: {exc.message}"), exit_code=1)
        return
    except Exception as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error("unknown_error", str(exc)), exit_code=1)
        return

    _emit_and_exit(env.ok({"vin": vin, **status_data}, warnings=warnings))
