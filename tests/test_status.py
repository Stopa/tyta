"""Tests for core/status.py and cli/status.py."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from tyta.core.client import API_BASE_URL, ToyotaClient
from tyta.core.status import get_status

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
        "locationAcquisitionDatetime": "2026-03-23T10:00:00Z",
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


def _mock_status_endpoints():
    """Register all 5 status-related mocks (vehicle list + 4 status endpoints)."""
    respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
        return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
    )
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


# ---------------------------------------------------------------------------
# core/status.py — async unit tests
# ---------------------------------------------------------------------------


async def test_get_status_returns_all_sections(client):
    """get_status returns telemetry, location, remote_status, health."""
    with respx.mock:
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
        result = await get_status(client, "VIN1234567890")

    assert "telemetry" in result
    assert "location" in result
    assert "remote_status" in result
    assert "health" in result


async def test_get_status_telemetry_payload(client):
    """Telemetry section contains the payload from API."""
    with respx.mock:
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
        result = await get_status(client, "VIN1234567890")

    assert result["telemetry"]["fuelLevel"] == 80
    assert result["telemetry"]["fuelType"] == "Hybrid"


async def test_get_status_none_payload(client):
    """Handles endpoints returning no payload gracefully (returns None)."""
    no_payload = {"status": "OK"}
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(200, json=no_payload)
        )
        respx.get(f"{API_BASE_URL}/v1/location").mock(
            return_value=httpx.Response(200, json=no_payload)
        )
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=httpx.Response(200, json=no_payload)
        )
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=httpx.Response(200, json=no_payload)
        )
        result = await get_status(client, "VIN1234567890")

    assert result["telemetry"] is None
    assert result["location"] is None
    assert result["remote_status"] is None
    assert result["health"] is None


# ---------------------------------------------------------------------------
# cli/status.py — synchronous CLI integration tests
# ---------------------------------------------------------------------------


def test_cli_status_success_with_explicit_vin(valid_token_file):
    """tyta status --vin <vin> returns ok envelope with all status sections."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_status_endpoints()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert "telemetry" in data["data"]
    assert "location" in data["data"]
    assert "remote_status" in data["data"]
    assert "health" in data["data"]


def test_cli_status_auto_select_emits_warning(valid_token_file):
    """tyta status without VIN emits warning when auto-selecting single vehicle."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_status_endpoints()
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "status"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert len(data["warnings"]) == 1
    assert "VIN1234567890" in data["warnings"][0]


def test_cli_status_explicit_vin_no_warnings(valid_token_file):
    """tyta status with explicit --vin does NOT produce auto-select warnings."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_status_endpoints()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["warnings"] == []


def test_cli_status_not_authenticated(tmp_auth_path):
    """tyta status returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "status"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_status_vehicle_not_found(valid_token_file):
    """tyta status --vin with unknown VIN returns vehicle_not_found error."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "status", "--vin", "BAD_VIN"],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_status_token_expired(expired_token_file):
    """tyta status returns token_expired when tokens are expired."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(app, ["-j", "--auth-file", str(expired_token_file), "status"])

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


def test_cli_status_no_vehicles(valid_token_file):
    """tyta status returns no_vehicles when account has no linked vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(app, ["-j", "--auth-file", str(valid_token_file), "status"])

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_status_api_error_on_status_fetch(valid_token_file):
    """tyta status returns api_error when a status endpoint returns non-2xx."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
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
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_status_vin_resolution_api_error(valid_token_file):
    """tyta status returns api_error when vehicles list endpoint fails."""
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
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_status_remote_status_includes_caution_count(valid_token_file):
    """tyta status envelope includes cautionOverallCount in remote_status payload."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_status_endpoints()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    remote = data["data"]["remote_status"]
    assert "cautionOverallCount" in remote
    assert remote["cautionOverallCount"] == 0


def test_cli_status_remote_status_includes_occurrence_date(valid_token_file):
    """tyta status envelope includes occurrenceDate in remote_status payload."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_status_endpoints()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    remote = data["data"]["remote_status"]
    assert "occurrenceDate" in remote
    assert remote["occurrenceDate"] == "2026-03-23T10:00:00Z"
