"""toyota auth subcommands: login, logout, status."""

from __future__ import annotations

import asyncio
import getpass
import json
import os
import sys

import typer
from loguru import logger

from mytoyota.core import auth as core_auth
from mytoyota.core import envelope as env

app = typer.Typer(
    name="auth",
    help="Manage Toyota account authentication.",
    no_args_is_help=True,
)


def _get_debug() -> bool:
    from mytoyota.cli.main import _get_state

    return _get_state().get("debug", False)


def _get_auth_path_override() -> str | None:
    from mytoyota.cli.main import _get_state

    return _get_state().get("auth_file")


def _emit_and_exit(data: dict, exit_code: int = 0) -> None:
    """Print JSON envelope and raise SystemExit directly."""
    print(json.dumps(data, indent=2))
    sys.exit(exit_code)


@app.command("login")
def login() -> None:
    """Authenticate with Toyota and save credentials."""
    debug = _get_debug()
    auth_path = core_auth.get_auth_path(_get_auth_path_override())

    # Collect credentials — use env vars if available
    username = os.environ.get("TOYOTA_USERNAME")
    password = os.environ.get("TOYOTA_PASSWORD")

    if not username:
        username = typer.prompt("Toyota username (email)")
    if not password:
        password = getpass.getpass("Toyota password: ")

    try:
        token_data = asyncio.run(core_auth.login(username, password, auth_path))
    except core_auth.InvalidUsernameError as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error(exc.code, exc.message), exit_code=1)
        return
    except core_auth.AuthError as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error(exc.code, exc.message), exit_code=1)
        return
    except json.JSONDecodeError:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(
            env.error("invalid_config", "Received malformed JSON from Toyota API."), exit_code=1
        )
        return
    except Exception as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        logger.debug(f"Unexpected error during login: {exc}")
        _emit_and_exit(env.error("unknown_error", str(exc)), exit_code=1)
        return

    _emit_and_exit(
        env.ok(
            {
                "message": "Logged in successfully.",
                "username": token_data["username"],
                "expires_at": token_data["expires_at"],
            }
        )
    )


@app.command("logout")
def logout() -> None:
    """Delete saved credentials."""
    debug = _get_debug()
    auth_path = core_auth.get_auth_path(_get_auth_path_override())

    try:
        deleted = core_auth.logout(auth_path)
    except Exception as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error("unknown_error", str(exc)), exit_code=1)
        return

    if deleted:
        _emit_and_exit(env.ok({"message": "Logged out successfully."}))
    else:
        _emit_and_exit(env.ok({"message": "Already logged out (no token file found)."}))


@app.command("status")
def auth_status() -> None:
    """Show current authentication status."""
    debug = _get_debug()
    auth_path = core_auth.get_auth_path(_get_auth_path_override())

    try:
        result = core_auth.status(auth_path)
    except Exception as exc:
        if debug:
            import traceback

            traceback.print_exc(file=sys.stderr)
        _emit_and_exit(env.error("unknown_error", str(exc)), exit_code=1)
        return

    _emit_and_exit(env.ok(result))
