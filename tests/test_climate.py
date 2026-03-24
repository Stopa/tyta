"""Tests for core/climate.py and cli/climate.py."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from tyta.core.client import API_BASE_URL, ToyotaClient
from tyta.core.climate import (
    get_climate_settings,
    get_climate_status,
    send_climate_off,
    send_climate_on,
    update_climate_settings,
)

# ---------------------------------------------------------------------------
# Sample API responses
# ---------------------------------------------------------------------------

SAMPLE_CLIMATE_STATUS = {
    "status": "OK",
    "payload": {
        "status": True,
        "type": "AC",
        "startedAt": "2026-03-23T10:00:00Z",
        "duration": 600,
        "currentTemperature": {
            "value": 22.0,
            "unit": "C",
            "timestamp": "2026-03-23T10:00:00Z",
        },
        "targetTemperature": {"value": 20.0, "unit": "C"},
        "options": {"frontDefogger": False, "rearDefogger": False},
    },
}

SAMPLE_CLIMATE_SETTINGS = {
    "status": "OK",
    "payload": {
        "temperature": 20.0,
        "temperatureUnit": "C",
        "settingsOn": True,
        "maxTemp": 32.0,
        "minTemp": 16.0,
        "tempInterval": 0.5,
        "acOperations": [],
    },
}

SAMPLE_STATUS_OK = {"status": "OK"}

SAMPLE_VEHICLE = {
    "vin": "VIN1234567890",
    "nickName": "My Toyota",
    "modelName": "Corolla",
    "modelYear": "2023",
    "color": "White",
    "brand": "TOYOTA",
    "fuelType": "Hybrid",
    "evVehicle": True,
}


@pytest.fixture
def client() -> ToyotaClient:
    return ToyotaClient(access_token="token", uuid="uuid-1234")


# ---------------------------------------------------------------------------
# core/climate.py — async unit tests
# ---------------------------------------------------------------------------


async def test_get_climate_status_returns_payload(client):
    """get_climate_status returns the payload from API response."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = await get_climate_status(client, "VIN1234567890")

    assert result is not None
    assert result["status"] is True
    assert result["type"] == "AC"


async def test_get_climate_status_no_payload(client):
    """get_climate_status returns None when API returns no payload."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json={"status": "OK"})
        )
        result = await get_climate_status(client, "VIN1234567890")

    assert result is None


async def test_get_climate_settings_returns_payload(client):
    """get_climate_settings returns the payload from API response."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        result = await get_climate_settings(client, "VIN1234567890")

    assert result is not None
    assert result["temperature"] == 20.0
    assert result["temperatureUnit"] == "C"


async def test_update_climate_settings_read_modify_write(client):
    """update_climate_settings fetches current settings, applies overrides, and PUTs back."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        put_route = respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = await update_climate_settings(client, "VIN1234567890", temperature=22.0)

    assert result["status"] == "command_queued"
    put_body = json.loads(put_route.calls[0].request.content)
    # The updated temperature should be reflected
    assert put_body["temperature"] == 22.0
    # Other fields should be preserved from the original settings
    assert put_body["temperatureUnit"] == "C"
    assert put_body["settingsOn"] is True


async def test_update_climate_settings_unit(client):
    """update_climate_settings applies unit override."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        put_route = respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        await update_climate_settings(client, "VIN1234567890", unit="F")

    put_body = json.loads(put_route.calls[0].request.content)
    assert put_body["temperatureUnit"] == "F"


async def test_update_climate_settings_on(client):
    """update_climate_settings applies settings_on=True."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        put_route = respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        await update_climate_settings(client, "VIN1234567890", settings_on=True)

    put_body = json.loads(put_route.calls[0].request.content)
    assert put_body["settingsOn"] is True


async def test_update_climate_settings_off(client):
    """update_climate_settings applies settings_on=False."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        put_route = respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        await update_climate_settings(client, "VIN1234567890", settings_on=False)

    put_body = json.loads(put_route.calls[0].request.content)
    assert put_body["settingsOn"] is False


async def test_send_climate_on_returns_queued(client):
    """send_climate_on returns command_queued status with start command."""
    with respx.mock:
        route = respx.post(f"{API_BASE_URL}/v1/global/remote/climate-control").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = await send_climate_on(client, "VIN1234567890")

    assert result["status"] == "command_queued"
    body = json.loads(route.calls[0].request.content)
    assert body["command"] == "start"


async def test_send_climate_off_returns_queued(client):
    """send_climate_off returns command_queued status with stop command."""
    with respx.mock:
        route = respx.post(f"{API_BASE_URL}/v1/global/remote/climate-control").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = await send_climate_off(client, "VIN1234567890")

    assert result["status"] == "command_queued"
    body = json.loads(route.calls[0].request.content)
    assert body["command"] == "stop"


# ---------------------------------------------------------------------------
# CLI integration tests
# ---------------------------------------------------------------------------


def _mock_vehicle_list():
    respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
        return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
    )


def test_cli_climate_status_success(valid_token_file):
    """tyta climate status returns ok envelope with climate status data."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert data["data"]["climate_status"]["type"] == "AC"


def test_cli_climate_settings_success(valid_token_file):
    """tyta climate settings returns ok envelope with climate settings data."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "settings",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["climate_settings"]["temperature"] == 20.0


def test_cli_climate_set_temperature(valid_token_file):
    """tyta climate set --temperature applies read-modify-write."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "set",
                "--vin",
                "VIN1234567890",
                "--temperature",
                "22.0",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["status"] == "command_queued"


def test_cli_climate_set_on(valid_token_file):
    """tyta climate set --on updates settingsOn to True."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        put_route = respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "set",
                "--vin",
                "VIN1234567890",
                "--on",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    put_body = json.loads(put_route.calls[0].request.content)
    assert put_body["settingsOn"] is True


def test_cli_climate_set_off(valid_token_file):
    """tyta climate set --off updates settingsOn to False."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        put_route = respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "set",
                "--vin",
                "VIN1234567890",
                "--off",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    put_body = json.loads(put_route.calls[0].request.content)
    assert put_body["settingsOn"] is False


def test_cli_climate_set_on_and_off_mutually_exclusive(valid_token_file):
    """tyta climate set --on --off returns usage error (exit code 2)."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "-j",
            "--auth-file",
            str(valid_token_file),
            "climate",
            "set",
            "--vin",
            "VIN1234567890",
            "--on",
            "--off",
        ],
    )

    assert result.exit_code == 2, result.output


def test_cli_climate_on_returns_queued(valid_token_file):
    """tyta climate on returns command_queued envelope."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/climate-control").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "on",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["status"] == "command_queued"


def test_cli_climate_off_returns_queued(valid_token_file):
    """tyta climate off returns command_queued envelope."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/climate-control").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "off",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["status"] == "command_queued"


def test_cli_climate_status_not_authenticated(tmp_auth_path):
    """tyta climate status returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "climate", "status"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_climate_status_api_error(valid_token_file):
    """tyta climate status returns api_error when endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_climate_set_unit(valid_token_file):
    """tyta climate set --unit changes temperatureUnit."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        put_route = respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "set",
                "--vin",
                "VIN1234567890",
                "--unit",
                "F",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    put_body = json.loads(put_route.calls[0].request.content)
    assert put_body["temperatureUnit"] == "F"


def test_cli_climate_status_token_expired(expired_token_file):
    """tyta climate status returns token_expired when tokens are expired."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(
            app, ["-j", "--auth-file", str(expired_token_file), "climate", "status"]
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


def test_cli_climate_status_no_vehicles(valid_token_file):
    """tyta climate status returns no_vehicles when account has no linked vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(
            app, ["-j", "--auth-file", str(valid_token_file), "climate", "status"]
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_climate_status_vehicle_not_found(valid_token_file):
    """tyta climate status returns vehicle_not_found for unknown VIN."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "BAD_VIN",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_climate_status_vin_resolution_api_error(valid_token_file):
    """tyta climate status returns api_error when vehicles endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_climate_settings_not_authenticated(tmp_auth_path):
    """tyta climate settings returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "climate", "settings"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_climate_settings_api_error(valid_token_file):
    """tyta climate settings returns api_error when settings endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "settings",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_climate_set_not_authenticated(tmp_auth_path):
    """tyta climate set returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "climate", "set", "--temperature", "20.0"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_climate_set_api_error(valid_token_file):
    """tyta climate set returns api_error when settings GET endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "set",
                "--vin",
                "VIN1234567890",
                "--temperature",
                "22.0",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_climate_on_not_authenticated(tmp_auth_path):
    """tyta climate on returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "climate", "on"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_climate_on_api_error(valid_token_file):
    """tyta climate on returns api_error when climate control endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/climate-control").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "on",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_climate_off_not_authenticated(tmp_auth_path):
    """tyta climate off returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "climate", "off"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_climate_off_api_error(valid_token_file):
    """tyta climate off returns api_error when climate control endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/climate-control").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "off",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_climate_set_auto_select_warning(valid_token_file):
    """tyta climate set without VIN emits warning when auto-selecting single vehicle."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        respx.put(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "set",
                "--temperature",
                "21.0",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    # Auto-select warning should be present
    assert len(data["warnings"]) == 1
    assert "VIN1234567890" in data["warnings"][0]


def test_cli_climate_status_invalid_config(tmp_path):
    """tyta climate status returns invalid_config for malformed token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    bad_token_file = tmp_path / "auth.json"
    bad_token_file.write_text("not valid json {{{")

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(bad_token_file), "climate", "status"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "invalid_config"


def test_cli_climate_status_unknown_error(valid_token_file):
    """tyta climate status returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.climate.get_climate_status",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "climate",
                    "status",
                    "--vin",
                    "VIN1234567890",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_climate_settings_unknown_error(valid_token_file):
    """tyta climate settings returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.climate.get_climate_settings",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "climate",
                    "settings",
                    "--vin",
                    "VIN1234567890",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_climate_set_unknown_error(valid_token_file):
    """tyta climate set returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.climate.update_climate_settings",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "climate",
                    "set",
                    "--vin",
                    "VIN1234567890",
                    "--temperature",
                    "20.0",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_climate_on_unknown_error(valid_token_file):
    """tyta climate on returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.climate.send_climate_on",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "climate",
                    "on",
                    "--vin",
                    "VIN1234567890",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_climate_off_unknown_error(valid_token_file):
    """tyta climate off returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.climate.send_climate_off",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "climate",
                    "off",
                    "--vin",
                    "VIN1234567890",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


# ---------------------------------------------------------------------------
# Phase 13: Enhanced climate status/settings — new fields tests
# ---------------------------------------------------------------------------


def test_cli_climate_status_includes_current_temperature(valid_token_file):
    """tyta climate status envelope includes currentTemperature field."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    cs = data["data"]["climate_status"]
    assert cs["currentTemperature"]["value"] == 22.0
    assert cs["currentTemperature"]["unit"] == "C"


def test_cli_climate_status_includes_target_temperature(valid_token_file):
    """tyta climate status envelope includes targetTemperature field."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    cs = data["data"]["climate_status"]
    assert cs["targetTemperature"]["value"] == 20.0


def test_cli_climate_status_includes_started_at(valid_token_file):
    """tyta climate status envelope includes startedAt field."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    cs = data["data"]["climate_status"]
    assert "startedAt" in cs
    assert cs["startedAt"] == "2026-03-23T10:00:00Z"


def test_cli_climate_status_includes_duration(valid_token_file):
    """tyta climate status envelope includes duration field."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    cs = data["data"]["climate_status"]
    assert cs["duration"] == 600


def test_cli_climate_status_includes_defoggers(valid_token_file):
    """tyta climate status envelope includes front/rear defogger options."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    cs = data["data"]["climate_status"]
    assert "options" in cs
    assert "frontDefogger" in cs["options"]
    assert "rearDefogger" in cs["options"]


SAMPLE_CLIMATE_SETTINGS_WITH_AC_OPS = {
    "status": "OK",
    "payload": {
        "temperature": 20.0,
        "temperatureUnit": "C",
        "settingsOn": True,
        "maxTemp": 32.0,
        "minTemp": 16.0,
        "tempInterval": 0.5,
        "acOperations": [
            {
                "categoryName": "defrost",
                "categoryDisplayName": "Defrost",
                "available": True,
                "acParameters": [
                    {
                        "name": "frontDefrost",
                        "displayName": "Front Defrost",
                        "enabled": True,
                        "available": True,
                    },
                    {
                        "name": "rearDefrost",
                        "displayName": "Rear Defrost",
                        "enabled": False,
                        "available": True,
                    },
                ],
            }
        ],
    },
}


def test_cli_climate_settings_includes_ac_operations(valid_token_file):
    """tyta climate settings envelope includes acOperations list."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS_WITH_AC_OPS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "climate",
                "settings",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    cs = data["data"]["climate_settings"]
    assert "acOperations" in cs
    ops = cs["acOperations"]
    assert len(ops) == 1
    assert ops[0]["categoryName"] == "defrost"
    params = ops[0]["acParameters"]
    assert len(params) == 2
    assert params[0]["name"] == "frontDefrost"
    assert params[0]["enabled"] is True
    assert params[1]["name"] == "rearDefrost"
    assert params[1]["enabled"] is False
