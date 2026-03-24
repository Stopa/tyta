"""Tests for remote core and CLI."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
import respx
from httpx import Response
from typer.testing import CliRunner

from tyta.core.client import API_BASE_URL, ToyotaApiError, ToyotaClient
from tyta.core.remote import (
    CMD_DOOR_LOCK,
    CMD_DOOR_UNLOCK,
    CMD_FIND_VEHICLE,
    CMD_HAZARD_OFF,
    CMD_HAZARD_ON,
    CMD_HEADLIGHT_OFF,
    CMD_HEADLIGHT_ON,
    CMD_SOUND_HORN,
    VEHICLE_COMMAND_ENDPOINT,
    send_command,
)

# ---------------------------------------------------------------------------
# Fixtures & helpers
# ---------------------------------------------------------------------------

ACCESS_TOKEN = "tok-remote-test"
UUID = "uuid-remote-test"
SAMPLE_VIN = "REMOTE000000VIN01"

COMMAND_OK_RESPONSE = {"status": 0, "message": "Command accepted"}

runner = CliRunner()


def make_client() -> ToyotaClient:
    return ToyotaClient(access_token=ACCESS_TOKEN, uuid=UUID)


def run_remote(args: list, auth_file: Path, config_file: Path | None = None) -> object:
    """Invoke remote CLI commands with auth and optional config file."""
    from tyta.cli.main import app

    base_args = ["-j", "--auth-file", str(auth_file)]
    if config_file is not None:
        base_args += ["--config-file", str(config_file)]
    return runner.invoke(app, base_args + ["remote"] + args, catch_exceptions=False)


# ---------------------------------------------------------------------------
# Core: send_command
# ---------------------------------------------------------------------------


class TestSendCommand:
    @respx.mock
    @pytest.mark.asyncio
    async def test_sends_correct_command_body(self) -> None:
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        client = make_client()
        await send_command(client, vin=SAMPLE_VIN, command=CMD_DOOR_LOCK)

        assert route.called
        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_DOOR_LOCK
        assert "beepCount" not in body

    @respx.mock
    @pytest.mark.asyncio
    async def test_sends_beep_count_when_provided(self) -> None:
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        client = make_client()
        await send_command(client, vin=SAMPLE_VIN, command=CMD_SOUND_HORN, beep_count=3)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_SOUND_HORN
        assert body["beepCount"] == 3

    @respx.mock
    @pytest.mark.asyncio
    async def test_vin_in_header(self) -> None:
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        client = make_client()
        await send_command(client, vin=SAMPLE_VIN, command=CMD_DOOR_LOCK)

        assert route.calls[0].request.headers.get("vin") == SAMPLE_VIN

    @respx.mock
    @pytest.mark.asyncio
    async def test_api_error_propagates(self) -> None:
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(403, text="Forbidden")
        )

        client = make_client()
        with pytest.raises(ToyotaApiError):
            await send_command(client, vin=SAMPLE_VIN, command=CMD_DOOR_LOCK)

    @pytest.mark.parametrize(
        "command",
        [
            CMD_DOOR_LOCK,
            CMD_DOOR_UNLOCK,
            CMD_SOUND_HORN,
            CMD_HEADLIGHT_ON,
            CMD_HEADLIGHT_OFF,
            CMD_HAZARD_ON,
            CMD_HAZARD_OFF,
            CMD_FIND_VEHICLE,
        ],
    )
    @respx.mock
    @pytest.mark.asyncio
    async def test_all_command_constants(self, command: str) -> None:
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        client = make_client()
        result = await send_command(client, vin=SAMPLE_VIN, command=command)
        assert result == COMMAND_OK_RESPONSE


# ---------------------------------------------------------------------------
# CLI: remote commands
# ---------------------------------------------------------------------------


class TestCLIRemote:
    @respx.mock
    def test_lock_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(["lock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"
        assert "message" in output["data"]

    @respx.mock
    def test_unlock_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(["unlock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"

    @respx.mock
    def test_horn_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(["horn", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"

    @respx.mock
    def test_find_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(["find", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"

    @respx.mock
    def test_headlights_on_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(
            ["headlights", "on", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"

    @respx.mock
    def test_headlights_off_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(
            ["headlights", "off", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"

    @respx.mock
    def test_hazard_on_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(
            ["hazard", "on", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"

    @respx.mock
    def test_hazard_off_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        result = run_remote(
            ["hazard", "off", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["status"] == "command_queued"

    @respx.mock
    def test_lock_api_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(503, text="Service Unavailable")
        )

        result = run_remote(["lock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    def test_lock_not_authenticated(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        result = run_remote(["lock", "--vin", SAMPLE_VIN], tmp_auth_path, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "not_authenticated"

    def test_no_wait_flag_accepted(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        """Verify --wait flag is not implemented (treated as unknown option by Typer)."""
        result = run_remote(
            ["lock", "--vin", SAMPLE_VIN, "--wait"], valid_token_file, tmp_config_path
        )
        # --wait is not a valid option; Typer returns exit code 2
        assert result.exit_code == 2

    @respx.mock
    def test_auto_select_single_vehicle_warns(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        # Don't pass --vin; single vehicle should be auto-selected with warning
        result = run_remote(["lock"], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        assert len(output["warnings"]) == 1
        assert "only available vehicle" in output["warnings"][0]

    @respx.mock
    def test_find_sends_find_vehicle_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["find", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_FIND_VEHICLE

    @respx.mock
    def test_lock_sends_door_lock_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["lock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_DOOR_LOCK

    @respx.mock
    def test_unlock_sends_door_unlock_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["unlock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_DOOR_UNLOCK

    @respx.mock
    def test_headlights_on_sends_correct_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["headlights", "on", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_HEADLIGHT_ON

    @respx.mock
    def test_headlights_off_sends_correct_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["headlights", "off", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_HEADLIGHT_OFF

    @respx.mock
    def test_hazard_on_sends_correct_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["hazard", "on", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_HAZARD_ON

    @respx.mock
    def test_hazard_off_sends_correct_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["hazard", "off", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_HAZARD_OFF

    @respx.mock
    def test_horn_sends_sound_horn_command(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(200, json=COMMAND_OK_RESPONSE)
        )

        run_remote(["horn", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)

        body = json.loads(route.calls[0].request.content)
        assert body["command"] == CMD_SOUND_HORN

    @respx.mock
    def test_no_vehicles_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        """Test NoVehiclesError when account has no vehicles."""
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": []})
        )

        result = run_remote(["lock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "no_vehicles"

    def test_malformed_token_file(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        """Test invalid_config error when token file is malformed JSON."""
        tmp_auth_path.write_text("not-valid-json{")

        result = run_remote(["lock", "--vin", SAMPLE_VIN], tmp_auth_path, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_config"

    @respx.mock
    def test_vehicle_not_found_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": "DIFFERENT_VIN_12345"}]})
        )

        result = run_remote(["lock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "vehicle_not_found"

    @respx.mock
    def test_unknown_error_handled(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        """Ensure unknown exceptions are caught and returned as unknown_error."""
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            side_effect=RuntimeError("Unexpected error")
        )

        result = run_remote(["lock", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"


def _parse_first_json(text: str) -> dict:
    """Parse the first JSON object from output that may also contain a traceback."""
    obj, _ = json.JSONDecoder().raw_decode(text.strip())
    return obj  # type: ignore[return-value]


class TestCLIRemoteErrorPaths:
    """Cover the remaining error branches in cli/remote.py."""

    def test_token_expired_error(self, expired_token_file: Path, tmp_config_path: Path) -> None:
        from tyta.core.auth import TokenExpiredError

        with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
            result = run_remote(["lock", "--vin", SAMPLE_VIN], expired_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "token_expired"

    def test_malformed_token_debug_mode(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        tmp_auth_path.write_text("not-valid-json{")
        from tyta.cli.main import app

        result = runner.invoke(
            app,
            [
                "-j",
                "--debug",
                "--auth-file",
                str(tmp_auth_path),
                "remote",
                "lock",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_config"

    @respx.mock
    def test_vehicle_api_error_debug_mode(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(500, text="Internal Server Error")
        )
        from tyta.cli.main import app

        result = runner.invoke(
            app,
            [
                "--debug",
                "-j",
                "--auth-file",
                str(valid_token_file),
                "remote",
                "lock",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    @respx.mock
    def test_command_api_error_debug_mode(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            return_value=Response(503, text="Service Unavailable")
        )
        from tyta.cli.main import app

        result = runner.invoke(
            app,
            [
                "--debug",
                "-j",
                "--auth-file",
                str(valid_token_file),
                "remote",
                "lock",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    @respx.mock
    def test_unknown_error_debug_mode(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.post(f"{API_BASE_URL}{VEHICLE_COMMAND_ENDPOINT}").mock(
            side_effect=RuntimeError("unexpected boom")
        )
        from tyta.cli.main import app

        result = runner.invoke(
            app,
            [
                "--debug",
                "-j",
                "--auth-file",
                str(valid_token_file),
                "remote",
                "lock",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"
