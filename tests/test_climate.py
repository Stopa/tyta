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
)

# ---------------------------------------------------------------------------
# Sample API responses
# ---------------------------------------------------------------------------

SAMPLE_CLIMATE_STATUS = {
    "status": "OK",
    "payload": {
        "status": "running",
        "startedAt": "2026-03-23T10:00:00Z",
        "updatedAt": "2026-03-23T10:05:00Z",
        "duration": 10,
        "currentTemperature": {"value": 22.0, "unit": "C"},
        "targetTemperature": {"value": 20.0, "unit": "C"},
        "heatingOptions": {
            "frontDefroster": "off",
            "rearDefogger": "off",
            "steeringHeater": "off",
        },
        "seatOptions": {
            "driverSeat": "off",
            "passengerSeat": "off",
            "rearDriverSeat": "off",
            "rearPassengerSeat": "off",
        },
    },
}

SAMPLE_CLIMATE_SETTINGS = {
    "status": "OK",
    "payload": {
        "duration": 10,
        "temperature": {"value": 20.0, "unit": "C"},
        "heatingOptions": {
            "frontDefroster": "off",
            "rearDefogger": "off",
            "steeringHeater": "off",
        },
        "seatOptions": {
            "driverSeat": "off",
            "passengerSeat": "off",
            "rearDriverSeat": "off",
            "rearPassengerSeat": "off",
        },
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
        )
        result = await get_climate_status(client, "VIN1234567890")

    assert result is not None
    assert result["status"] == "running"


async def test_get_climate_status_no_payload(client):
    """get_climate_status returns None when API returns no payload."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
            return_value=httpx.Response(200, json={"status": "OK"})
        )
        result = await get_climate_status(client, "VIN1234567890")

    assert result is None


async def test_get_climate_settings_returns_payload(client):
    """get_climate_settings returns the payload from API response."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        result = await get_climate_settings(client, "VIN1234567890")

    assert result is not None
    assert result["temperature"]["value"] == 20.0
    assert result["temperature"]["unit"] == "C"


async def test_send_climate_on_returns_queued(client):
    """send_climate_on returns command_queued status with start command."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        route = respx.post(f"{API_BASE_URL}/v2/remote/climate-control").mock(
            return_value=httpx.Response(200, json=SAMPLE_STATUS_OK)
        )
        result = await send_climate_on(client, "VIN1234567890")

    assert result["status"] == "command_queued"
    body = json.loads(route.calls[0].request.content)
    assert body["command"] == "start"
    assert body["temperature"] == SAMPLE_CLIMATE_SETTINGS["payload"]["temperature"]


async def test_send_climate_off_returns_queued(client):
    """send_climate_off returns command_queued status with stop command."""
    with respx.mock:
        route = respx.post(f"{API_BASE_URL}/v2/remote/climate-control").mock(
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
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
    assert data["data"]["climate_status"]["status"] == "running"


def test_cli_climate_settings_success(valid_token_file):
    """tyta climate settings returns ok envelope with climate settings data."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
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
    assert data["data"]["climate_settings"]["temperature"]["value"] == 20.0


def test_cli_climate_on_returns_queued(valid_token_file):
    """tyta climate on returns command_queued envelope."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        respx.post(f"{API_BASE_URL}/v2/remote/climate-control").mock(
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
        respx.post(f"{API_BASE_URL}/v2/remote/climate-control").mock(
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
            return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
        )
        respx.post(f"{API_BASE_URL}/v2/remote/climate-control").mock(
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
        respx.post(f"{API_BASE_URL}/v2/remote/climate-control").mock(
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
# Climate status/settings field coverage
# ---------------------------------------------------------------------------


def test_cli_climate_status_includes_current_temperature(valid_token_file):
    """tyta climate status envelope includes currentTemperature field."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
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
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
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
    assert cs["duration"] == 10


def test_cli_climate_status_includes_heating_options(valid_token_file):
    """tyta climate status envelope includes heatingOptions field."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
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
    assert "heatingOptions" in cs
    assert cs["heatingOptions"]["frontDefroster"] == "off"
    assert cs["heatingOptions"]["rearDefogger"] == "off"


def test_cli_climate_settings_includes_heating_and_seat_options(valid_token_file):
    """tyta climate settings envelope includes heatingOptions and seatOptions."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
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
    cs = data["data"]["climate_settings"]
    assert cs["heatingOptions"]["frontDefroster"] == "off"
    assert cs["seatOptions"]["driverSeat"] == "off"
    assert cs["duration"] == 10
