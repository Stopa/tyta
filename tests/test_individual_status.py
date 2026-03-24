"""Tests for Phase 15 individual status endpoint commands.

Covers:
- core/status.py individual functions: get_telemetry, get_location,
  get_remote_status, get_health
- cli/status.py: tyta telemetry, tyta health
- cli/location.py: tyta location
- cli/remote.py: tyta remote (no subcommand)
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from tyta.core.client import API_BASE_URL, ToyotaClient
from tyta.core.status import get_health, get_location, get_remote_status, get_telemetry

# ---------------------------------------------------------------------------
# Sample API responses
# ---------------------------------------------------------------------------

SAMPLE_TELEMETRY = {
    "status": "OK",
    "payload": {
        "fuelType": "Hybrid",
        "odometer": {"unit": "km", "value": 12345.0},
        "fuelLevel": 80,
        "timestamp": "2026-03-23T10:00:00Z",
    },
}

SAMPLE_LOCATION = {
    "status": "OK",
    "payload": {
        "lastTimestamp": "2026-03-23T10:00:00Z",
        "vehicleLocation": {
            "displayName": "123 Main St",
            "latitude": 52.3,
            "longitude": 4.9,
            "locationAcquisitionDatetime": "2026-03-23T10:00:00Z",
        },
        "vin": "VIN1234567890",
    },
}

SAMPLE_REMOTE_STATUS = {
    "status": "OK",
    "payload": {
        "vehicleStatus": [
            {
                "category": "doors",
                "displayOrder": 1,
                "sections": [
                    {"section": "frontLeft", "values": [{"value": "locked", "status": 1}]}
                ],
            }
        ],
        "telemetry": {"odo": {"unit": "km", "value": 12345.0}},
        "occurrenceDate": "2026-03-23T10:00:00Z",
        "cautionOverallCount": 0,
        "latitude": 52.3,
        "longitude": 4.9,
    },
}

SAMPLE_HEALTH = {
    "status": "OK",
    "payload": {
        "vin": "VIN1234567890",
        "warning": [],
        "quantityOfEngOilIcon": [],
        "wnglastUpdTime": "2026-03-23T10:00:00Z",
    },
}

SAMPLE_VEHICLE = {
    "vin": "VIN1234567890",
    "nickName": "My Toyota",
    "modelName": "Corolla",
    "modelYear": "2023",
    "color": "White",
    "brand": "TOYOTA",
    "fuelType": "Hybrid",
    "evVehicle": False,
}


@pytest.fixture
def client() -> ToyotaClient:
    return ToyotaClient(access_token="token", uuid="uuid-1234")


# ---------------------------------------------------------------------------
# core/status.py individual functions
# ---------------------------------------------------------------------------


async def test_get_telemetry_returns_payload(client):
    """get_telemetry returns the payload sub-dict."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(200, json=SAMPLE_TELEMETRY)
        )
        result = await get_telemetry(client, "VIN1234567890")
    assert result is not None
    assert result["fuelLevel"] == 80
    assert result["fuelType"] == "Hybrid"


async def test_get_telemetry_no_payload(client):
    """get_telemetry returns None when response has no payload."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(200, json={"status": "OK"})
        )
        result = await get_telemetry(client, "VIN1234567890")
    assert result is None


async def test_get_location_returns_payload(client):
    """get_location returns the payload sub-dict."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/location").mock(
            return_value=httpx.Response(200, json=SAMPLE_LOCATION)
        )
        result = await get_location(client, "VIN1234567890")
    assert result is not None
    assert result["vehicleLocation"]["latitude"] == 52.3


async def test_get_location_no_payload(client):
    """get_location returns None when response has no payload."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/location").mock(
            return_value=httpx.Response(200, json={"status": "OK"})
        )
        result = await get_location(client, "VIN1234567890")
    assert result is None


async def test_get_remote_status_returns_payload(client):
    """get_remote_status returns the payload sub-dict."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_REMOTE_STATUS)
        )
        result = await get_remote_status(client, "VIN1234567890")
    assert result is not None
    assert result["cautionOverallCount"] == 0


async def test_get_remote_status_no_payload(client):
    """get_remote_status returns None when response has no payload."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=httpx.Response(200, json={"status": "OK"})
        )
        result = await get_remote_status(client, "VIN1234567890")
    assert result is None


async def test_get_health_returns_payload(client):
    """get_health returns the payload sub-dict."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_HEALTH)
        )
        result = await get_health(client, "VIN1234567890")
    assert result is not None
    assert result["vin"] == "VIN1234567890"
    assert result["warning"] == []


async def test_get_health_no_payload(client):
    """get_health returns None when response has no payload."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=httpx.Response(200, json={"status": "OK"})
        )
        result = await get_health(client, "VIN1234567890")
    assert result is None


# ---------------------------------------------------------------------------
# CLI helpers
# ---------------------------------------------------------------------------


def _mock_vehicle_list():
    respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
        return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
    )


# ---------------------------------------------------------------------------
# tyta telemetry
# ---------------------------------------------------------------------------


def test_cli_telemetry_success(valid_token_file):
    """tyta telemetry --vin returns ok envelope with telemetry payload."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(200, json=SAMPLE_TELEMETRY)
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "telemetry", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert data["data"]["telemetry"]["fuelLevel"] == 80


def test_cli_telemetry_not_authenticated(tmp_auth_path):
    """tyta telemetry returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "telemetry"],
    )
    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_telemetry_token_expired(expired_token_file):
    """tyta telemetry returns token_expired when tokens are expired."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(app, ["-j", "--auth-file", str(expired_token_file), "telemetry"])

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


def test_cli_telemetry_no_vehicles(valid_token_file):
    """tyta telemetry returns no_vehicles when account has no linked vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "telemetry"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_telemetry_vehicle_not_found(valid_token_file):
    """tyta telemetry --vin with unknown VIN returns vehicle_not_found."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "telemetry", "--vin", "BAD_VIN"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_telemetry_vin_resolution_api_error(valid_token_file):
    """tyta telemetry returns api_error when vehicles list endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "telemetry", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_telemetry_api_error_with_debug(valid_token_file):
    """tyta telemetry --debug exits with code 1 on api_error."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    # Typer CliRunner mixes stdout/stderr by default; parse only first JSON object
    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--debug",
                "--auth-file",
                str(valid_token_file),
                "telemetry",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1
    # Output may contain traceback mixed in; extract the JSON part
    output = result.output
    json_start = output.find("{")
    json_end = output.rfind("}") + 1
    data = json.loads(output[json_start:json_end])
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_telemetry_unknown_error(valid_token_file):
    """tyta telemetry returns unknown_error on unexpected exception."""
    from unittest.mock import AsyncMock, patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with (
        patch(
            "tyta.core.status.get_telemetry",
            new=AsyncMock(side_effect=RuntimeError("unexpected")),
        ),
        respx.mock,
    ):
        _mock_vehicle_list()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "telemetry",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_telemetry_unknown_error_with_debug(valid_token_file):
    """tyta telemetry --debug exits code 1 on unknown_error."""
    from unittest.mock import AsyncMock, patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with (
        patch(
            "tyta.core.status.get_telemetry",
            new=AsyncMock(side_effect=RuntimeError("unexpected")),
        ),
        respx.mock,
    ):
        _mock_vehicle_list()
        result = runner.invoke(
            app,
            [
                "-j",
                "--debug",
                "--auth-file",
                str(valid_token_file),
                "telemetry",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1
    output = result.output
    json_start = output.find("{")
    json_end = output.rfind("}") + 1
    data = json.loads(output[json_start:json_end])
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_telemetry_api_error(valid_token_file):
    """tyta telemetry returns api_error on non-2xx from telemetry endpoint."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "telemetry", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_telemetry_auto_select_warning(valid_token_file):
    """tyta telemetry without --vin emits auto-select warning."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(200, json=SAMPLE_TELEMETRY)
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "telemetry"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert len(data["warnings"]) == 1
    assert "VIN1234567890" in data["warnings"][0]


# ---------------------------------------------------------------------------
# tyta location
# ---------------------------------------------------------------------------


def test_cli_location_success(valid_token_file):
    """tyta location --vin returns ok envelope with location payload."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/location").mock(
            return_value=httpx.Response(200, json=SAMPLE_LOCATION)
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "location", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert data["data"]["location"]["vehicleLocation"]["latitude"] == 52.3


def test_cli_location_not_authenticated(tmp_auth_path):
    """tyta location returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "location"],
    )
    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_location_token_expired(expired_token_file):
    """tyta location returns token_expired when tokens are expired."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(app, ["-j", "--auth-file", str(expired_token_file), "location"])

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


def test_cli_location_no_vehicles(valid_token_file):
    """tyta location returns no_vehicles when account has no linked vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "location"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_location_vehicle_not_found(valid_token_file):
    """tyta location --vin with unknown VIN returns vehicle_not_found."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "location", "--vin", "BAD_VIN"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_location_vin_resolution_api_error(valid_token_file):
    """tyta location returns api_error when vehicles list endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "location", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_location_unknown_error(valid_token_file):
    """tyta location returns unknown_error on unexpected exception."""
    from unittest.mock import AsyncMock, patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with (
        patch(
            "tyta.core.status.get_location",
            new=AsyncMock(side_effect=RuntimeError("unexpected")),
        ),
        respx.mock,
    ):
        _mock_vehicle_list()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "location",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_location_api_error(valid_token_file):
    """tyta location returns api_error on non-2xx from location endpoint."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/location").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "location", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


# ---------------------------------------------------------------------------
# tyta health
# ---------------------------------------------------------------------------


def test_cli_health_success(valid_token_file):
    """tyta health --vin returns ok envelope with health payload."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_HEALTH)
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "health", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert data["data"]["health"]["warning"] == []


def test_cli_health_not_authenticated(tmp_auth_path):
    """tyta health returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "health"],
    )
    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_health_token_expired(expired_token_file):
    """tyta health returns token_expired when tokens are expired."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(app, ["-j", "--auth-file", str(expired_token_file), "health"])

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


def test_cli_health_no_vehicles(valid_token_file):
    """tyta health returns no_vehicles when account has no linked vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "health"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_health_vehicle_not_found(valid_token_file):
    """tyta health --vin with unknown VIN returns vehicle_not_found."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "health", "--vin", "BAD_VIN"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_health_vin_resolution_api_error(valid_token_file):
    """tyta health returns api_error when vehicles list endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "health", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_health_unknown_error(valid_token_file):
    """tyta health returns unknown_error on unexpected exception."""
    from unittest.mock import AsyncMock, patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with (
        patch(
            "tyta.core.status.get_health",
            new=AsyncMock(side_effect=RuntimeError("unexpected")),
        ),
        respx.mock,
    ):
        _mock_vehicle_list()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "health",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_health_api_error_with_debug(valid_token_file):
    """tyta health --debug exits with code 1 on api_error."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--debug",
                "--auth-file",
                str(valid_token_file),
                "health",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1
    output = result.output
    json_start = output.find("{")
    json_end = output.rfind("}") + 1
    data = json.loads(output[json_start:json_end])
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_remote_no_subcommand_vehicle_not_found(valid_token_file):
    """tyta remote with no subcommand returns vehicle_not_found for bad VIN."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "remote", "--vin", "BAD_VIN"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_remote_no_subcommand_vin_resolution_api_error(valid_token_file):
    """tyta remote with no subcommand returns api_error when vehicles list fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "remote", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_health_api_error(valid_token_file):
    """tyta health returns api_error on non-2xx from health endpoint."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "health", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


# ---------------------------------------------------------------------------
# tyta remote (no subcommand) → shows remote status
# ---------------------------------------------------------------------------


def test_cli_remote_no_subcommand_shows_status(valid_token_file):
    """tyta remote with no subcommand returns ok envelope with remote_status payload."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_REMOTE_STATUS)
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "remote", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert "remote_status" in data["data"]
    assert data["data"]["remote_status"]["cautionOverallCount"] == 0


def test_cli_remote_no_subcommand_not_authenticated(tmp_auth_path):
    """tyta remote with no subcommand returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "remote"],
    )
    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_remote_no_subcommand_token_expired(expired_token_file):
    """tyta remote with no subcommand returns token_expired when tokens are expired."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(app, ["-j", "--auth-file", str(expired_token_file), "remote"])

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


def test_cli_remote_no_subcommand_no_vehicles(valid_token_file):
    """tyta remote with no subcommand returns no_vehicles when account has no vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "remote"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_remote_no_subcommand_auto_select_warning(valid_token_file):
    """tyta remote with no subcommand emits auto-select warning for single vehicle."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_REMOTE_STATUS)
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "remote"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert len(data["warnings"]) == 1
    assert "VIN1234567890" in data["warnings"][0]


def test_cli_remote_no_subcommand_api_error(valid_token_file):
    """tyta remote with no subcommand returns api_error on non-2xx."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "remote", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_remote_subcommands_still_work(valid_token_file):
    """tyta remote lock still works (subcommands not broken by callback change)."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
            return_value=httpx.Response(200, json={"status": "OK", "payload": {}})
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "remote",
                "lock",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["status"] == "command_queued"


# ---------------------------------------------------------------------------
# tyta status still works (regression)
# ---------------------------------------------------------------------------


def test_cli_status_still_works(valid_token_file):
    """tyta status still returns the combined envelope after Phase 15 refactor."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(200, json=SAMPLE_TELEMETRY)
        )
        respx.get(f"{API_BASE_URL}/v1/location").mock(
            return_value=httpx.Response(200, json=SAMPLE_LOCATION)
        )
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_REMOTE_STATUS)
        )
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_HEALTH)
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "status", "--vin", "VIN1234567890"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert "telemetry" in data["data"]
    assert "location" in data["data"]
    assert "remote_status" in data["data"]
    assert "health" in data["data"]
