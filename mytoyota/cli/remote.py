"""toyota remote subcommands: lock, unlock, horn, headlights, hazard, find."""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Annotated

import typer

from mytoyota.core import auth as core_auth
from mytoyota.core import envelope as env
from mytoyota.core import remote as core_remote
from mytoyota.core import vehicles as core_vehicles
from mytoyota.core.client import ToyotaApiError, ToyotaClient

app = typer.Typer(
    name="remote",
    help="Send remote commands to your vehicle.",
    no_args_is_help=True,
)

# Nested apps for headlights and hazard subcommand groups
headlights_app = typer.Typer(
    name="headlights",
    help="Control headlights.",
    no_args_is_help=True,
)
hazard_app = typer.Typer(
    name="hazard",
    help="Control hazard lights.",
    no_args_is_help=True,
)

app.add_typer(headlights_app, name="headlights")
app.add_typer(hazard_app, name="hazard")


def _get_state() -> dict:
    from mytoyota.cli.main import _get_state as _gs

    return _gs()


def _emit_and_exit(data: dict, exit_code: int = 0) -> None:
    print(json.dumps(data, indent=2))
    sys.exit(exit_code)


async def _send(vin_flag: str | None, command: str, beep_count: int | None = None) -> None:
    """Core helper for all remote commands."""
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
        await core_remote.send_command(client, vin=vin, command=command, beep_count=beep_count)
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

    response = env.ok(
        {
            "status": "command_queued",
            "message": f"{command.replace('-', ' ').title()} command sent. The vehicle may take a moment to respond.",
        },
        warnings=warnings,
    )
    _emit_and_exit(response)


# ---------------------------------------------------------------------------
# lock / unlock / horn / find
# ---------------------------------------------------------------------------


@app.command("lock")
def remote_lock(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Lock the vehicle doors."""
    asyncio.run(_send(vin, core_remote.CMD_DOOR_LOCK))


@app.command("unlock")
def remote_unlock(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Unlock the vehicle doors."""
    asyncio.run(_send(vin, core_remote.CMD_DOOR_UNLOCK))


@app.command("horn")
def remote_horn(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Sound the vehicle horn."""
    asyncio.run(_send(vin, core_remote.CMD_SOUND_HORN))


@app.command("find")
def remote_find(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Locate the vehicle by flashing lights and sounding the horn."""
    asyncio.run(_send(vin, core_remote.CMD_FIND_VEHICLE))


# ---------------------------------------------------------------------------
# headlights on / off
# ---------------------------------------------------------------------------


@headlights_app.command("on")
def headlights_on(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Turn headlights on."""
    asyncio.run(_send(vin, core_remote.CMD_HEADLIGHT_ON))


@headlights_app.command("off")
def headlights_off(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Turn headlights off."""
    asyncio.run(_send(vin, core_remote.CMD_HEADLIGHT_OFF))


# ---------------------------------------------------------------------------
# hazard on / off
# ---------------------------------------------------------------------------


@hazard_app.command("on")
def hazard_on(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Turn hazard lights on."""
    asyncio.run(_send(vin, core_remote.CMD_HAZARD_ON))


@hazard_app.command("off")
def hazard_off(
    vin: Annotated[
        str | None,
        typer.Option("--vin", help="VIN of the vehicle.", show_default=False),
    ] = None,
) -> None:
    """Turn hazard lights off."""
    asyncio.run(_send(vin, core_remote.CMD_HAZARD_OFF))
