"""Tests for core/electric.py and cli/electric.py."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from tyta.core.client import API_BASE_URL, ToyotaClient
from tyta.core.electric import (
    EV_12V_WARNING,
    _parse_time,
    get_electric_status,
    refresh_electric_realtime_status,
    send_charge_now,
    send_reserve_charge,
    send_set_charging_time,
)

# ---------------------------------------------------------------------------
# Sample API responses
# ---------------------------------------------------------------------------

SAMPLE_ELECTRIC_STATUS = {
    "status": "OK",
    "payload": {
        "batteryLevel": 80,
        "chargingStatus": "CHARGING",
        "evRange": {"unit": "km", "value": 45.0},
        "evRangeWithAc": {"unit": "km", "value": 38.0},
        "fuelLevel": 60,
        "fuelRange": {"unit": "km", "value": 350.0},
        "lastUpdateTimestamp": "2026-03-23T10:00:00Z",
        "remainingChargeTime": 45,
        "canSetNextChargingEvent": True,
    },
}

SAMPLE_REFRESH_RESPONSE = {"status": "OK"}

SAMPLE_COMMAND_RESPONSE = {"status": "OK", "payload": {"appRequestNo": "abc123"}}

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
# _parse_time — unit tests
# ---------------------------------------------------------------------------


def test_parse_time_valid():
    assert _parse_time("07:30") == {"hour": 7, "minute": 30}


def test_parse_time_midnight():
    assert _parse_time("00:00") == {"hour": 0, "minute": 0}


def test_parse_time_end_of_day():
    assert _parse_time("23:59") == {"hour": 23, "minute": 59}


def test_parse_time_invalid_format():
    with pytest.raises(ValueError, match="Invalid time format"):
        _parse_time("730")


def test_parse_time_invalid_hour():
    with pytest.raises(ValueError, match="Hour must be 0-23"):
        _parse_time("24:00")


def test_parse_time_invalid_minute():
    with pytest.raises(ValueError, match="Minute must be 0-59"):
        _parse_time("07:60")


def test_parse_time_non_integer():
    with pytest.raises(ValueError, match="Invalid time format"):
        _parse_time("ab:cd")


# ---------------------------------------------------------------------------
# core/electric.py — async unit tests
# ---------------------------------------------------------------------------


async def test_get_electric_status_returns_payload(client):
    """get_electric_status returns the payload from API response."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/electric/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_ELECTRIC_STATUS)
        )
        result = await get_electric_status(client, "VIN1234567890")

    assert result is not None
    assert result["batteryLevel"] == 80
    assert result["chargingStatus"] == "CHARGING"


async def test_get_electric_status_no_payload(client):
    """get_electric_status returns None when API returns no payload."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v1/global/remote/electric/status").mock(
            return_value=httpx.Response(200, json={"status": "OK"})
        )
        result = await get_electric_status(client, "VIN1234567890")

    assert result is None


async def test_refresh_electric_realtime_status_returns_dict(client):
    """refresh_electric_realtime_status returns status and message dict."""
    with respx.mock:
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/realtime-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_REFRESH_RESPONSE)
        )
        result = await refresh_electric_realtime_status(client, "VIN1234567890")

    assert result["status"] == "command_queued"
    assert "message" in result


async def test_send_charge_now_returns_queued(client):
    """send_charge_now returns command_queued status."""
    with respx.mock:
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = await send_charge_now(client, "VIN1234567890")

    assert result["status"] == "command_queued"
    assert "message" in result


async def test_send_reserve_charge_start_only(client):
    """send_reserve_charge with startOnly sends correct body."""
    with respx.mock:
        route = respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = await send_reserve_charge(
            client, "VIN1234567890", "MONDAY", "07:30", None, "startOnly"
        )

    assert result["status"] == "command_queued"
    sent_body = json.loads(route.calls[0].request.content)
    assert sent_body["command"] == "RESERVE_CHARGE"
    assert sent_body["reservationCharge"]["chargeType"] == "startOnly"
    assert sent_body["reservationCharge"]["day"] == "MONDAY"
    assert sent_body["reservationCharge"]["startTime"] == {"hour": 7, "minute": 30}
    assert "endTime" not in sent_body["reservationCharge"]


async def test_send_reserve_charge_start_end(client):
    """send_reserve_charge with startEnd includes endTime."""
    with respx.mock:
        route = respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = await send_reserve_charge(
            client, "VIN1234567890", "TUESDAY", "08:00", "10:00", "startEnd"
        )

    assert result["status"] == "command_queued"
    sent_body = json.loads(route.calls[0].request.content)
    assert sent_body["reservationCharge"]["endTime"] == {"hour": 10, "minute": 0}


async def test_send_set_charging_time_returns_queued(client):
    """send_set_charging_time returns command_queued status."""
    with respx.mock:
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = await send_set_charging_time(
            client, "VIN1234567890", "WEDNESDAY", "09:00", None, "startOnly"
        )

    assert result["status"] == "command_queued"


# ---------------------------------------------------------------------------
# CLI integration tests
# ---------------------------------------------------------------------------


def _mock_vehicle_list():
    respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
        return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
    )


def test_cli_electric_status_success(valid_token_file):
    """tyta electric status returns ok envelope with electric data."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/electric/status").mock(
            return_value=httpx.Response(200, json=SAMPLE_ELECTRIC_STATUS)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert data["data"]["electric_status"]["batteryLevel"] == 80


def test_cli_electric_refresh_always_includes_12v_warning(valid_token_file):
    """tyta electric refresh always includes the 12V battery warning."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/realtime-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_REFRESH_RESPONSE)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "refresh",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert EV_12V_WARNING in data["warnings"]
    assert data["data"]["status"] == "command_queued"


def test_cli_electric_refresh_12v_warning_always_present_even_with_auto_select(valid_token_file):
    """tyta electric refresh still has 12V warning even with auto-select vehicle warning."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/realtime-status").mock(
            return_value=httpx.Response(200, json=SAMPLE_REFRESH_RESPONSE)
        )
        # No --vin, so auto-select warning will also appear
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "electric", "refresh"],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    # Should have both the auto-select warning AND the 12V warning
    assert EV_12V_WARNING in data["warnings"]
    assert len(data["warnings"]) == 2


def test_cli_electric_charge_now_returns_queued(valid_token_file):
    """tyta electric charge-now returns command_queued envelope."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "charge-now",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["status"] == "command_queued"


def test_cli_electric_reserve_charge_start_only(valid_token_file):
    """tyta electric reserve-charge with --day and --start sends startOnly schedule."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        route = respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "reserve-charge",
                "--vin",
                "VIN1234567890",
                "--day",
                "MONDAY",
                "--start",
                "07:30",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["status"] == "command_queued"
    body = json.loads(route.calls[0].request.content)
    assert body["command"] == "RESERVE_CHARGE"
    assert body["reservationCharge"]["chargeType"] == "startOnly"


def test_cli_electric_reserve_charge_with_end_auto_upgrades_to_start_end(valid_token_file):
    """tyta electric reserve-charge with --end auto-sets charge-type to startEnd."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        route = respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "reserve-charge",
                "--vin",
                "VIN1234567890",
                "--day",
                "FRIDAY",
                "--start",
                "06:00",
                "--end",
                "08:00",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    body = json.loads(route.calls[0].request.content)
    assert body["reservationCharge"]["chargeType"] == "startEnd"
    assert body["reservationCharge"]["endTime"] == {"hour": 8, "minute": 0}


def test_cli_electric_set_charging_time(valid_token_file):
    """tyta electric set-charging-time returns command_queued envelope."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "set-charging-time",
                "--vin",
                "VIN1234567890",
                "--day",
                "WEDNESDAY",
                "--start",
                "22:00",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["status"] == "command_queued"


def test_cli_electric_status_not_authenticated(tmp_auth_path):
    """tyta electric status returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "electric", "status"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_electric_refresh_api_error(valid_token_file):
    """tyta electric refresh returns api_error on non-2xx response."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/realtime-status").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "refresh",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_electric_status_token_expired(expired_token_file):
    """tyta electric status returns token_expired when tokens are expired."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(
            app, ["-j", "--auth-file", str(expired_token_file), "electric", "status"]
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


def test_cli_electric_status_no_vehicles(valid_token_file):
    """tyta electric status returns no_vehicles when account has no linked vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(
            app, ["-j", "--auth-file", str(valid_token_file), "electric", "status"]
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_electric_status_vehicle_not_found(valid_token_file):
    """tyta electric status returns vehicle_not_found for unknown VIN."""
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
                "electric",
                "status",
                "--vin",
                "BAD_VIN",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_electric_status_vin_resolution_api_error(valid_token_file):
    """tyta electric status returns api_error when vehicles endpoint fails."""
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
                "electric",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_electric_status_api_error(valid_token_file):
    """tyta electric status returns api_error when electric status endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.get(f"{API_BASE_URL}/v1/global/remote/electric/status").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "status",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_electric_charge_now_not_authenticated(tmp_auth_path):
    """tyta electric charge-now returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "electric", "charge-now"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_electric_charge_now_api_error(valid_token_file):
    """tyta electric charge-now returns api_error when command endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "charge-now",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_electric_reserve_charge_api_error(valid_token_file):
    """tyta electric reserve-charge returns api_error when command endpoint fails."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "reserve-charge",
                "--vin",
                "VIN1234567890",
                "--day",
                "MONDAY",
                "--start",
                "07:30",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_electric_reserve_charge_invalid_time(valid_token_file):
    """tyta electric reserve-charge returns invalid_input for bad time format."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "reserve-charge",
                "--vin",
                "VIN1234567890",
                "--day",
                "MONDAY",
                "--start",
                "bad-time",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "invalid_input"


def test_cli_electric_set_charging_time_api_error(valid_token_file):
    """tyta electric set-charging-time returns api_error on command failure."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "set-charging-time",
                "--vin",
                "VIN1234567890",
                "--day",
                "FRIDAY",
                "--start",
                "22:00",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_electric_refresh_not_authenticated(tmp_auth_path):
    """tyta electric refresh returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "electric", "refresh"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_electric_reserve_charge_not_authenticated(tmp_auth_path):
    """tyta electric reserve-charge returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "-j",
            "--auth-file",
            str(tmp_auth_path),
            "electric",
            "reserve-charge",
            "--day",
            "MONDAY",
            "--start",
            "07:30",
        ],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_electric_set_charging_time_not_authenticated(tmp_auth_path):
    """tyta electric set-charging-time returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "-j",
            "--auth-file",
            str(tmp_auth_path),
            "electric",
            "set-charging-time",
            "--day",
            "MONDAY",
            "--start",
            "07:30",
        ],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_electric_set_charging_time_invalid_time(valid_token_file):
    """tyta electric set-charging-time returns invalid_input for bad time format."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "set-charging-time",
                "--vin",
                "VIN1234567890",
                "--day",
                "MONDAY",
                "--start",
                "bad-time",
            ],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "invalid_input"


def test_cli_electric_reserve_charge_with_explicit_start_end_type(valid_token_file):
    """tyta electric reserve-charge with --charge-type startEnd sends correct body."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        route = respx.post(f"{API_BASE_URL}/v1/global/remote/electric/command").mock(
            return_value=httpx.Response(200, json=SAMPLE_COMMAND_RESPONSE)
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "electric",
                "reserve-charge",
                "--vin",
                "VIN1234567890",
                "--day",
                "THURSDAY",
                "--start",
                "06:00",
                "--end",
                "08:00",
                "--charge-type",
                "startEnd",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    body = json.loads(route.calls[0].request.content)
    assert body["reservationCharge"]["chargeType"] == "startEnd"


def test_cli_electric_status_invalid_config(tmp_path):
    """tyta electric status returns invalid_config for malformed token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    bad_token_file = tmp_path / "auth.json"
    bad_token_file.write_text("not valid json {{{")

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(bad_token_file), "electric", "status"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "invalid_config"


def test_cli_electric_status_unknown_error(valid_token_file):
    """tyta electric status returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.electric.get_electric_status",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "electric",
                    "status",
                    "--vin",
                    "VIN1234567890",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_electric_refresh_unknown_error(valid_token_file):
    """tyta electric refresh returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.electric.refresh_electric_realtime_status",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "electric",
                    "refresh",
                    "--vin",
                    "VIN1234567890",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"


def test_cli_electric_charge_now_unknown_error(valid_token_file):
    """tyta electric charge-now returns unknown_error for unexpected exceptions."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        _mock_vehicle_list()
        with patch(
            "tyta.core.electric.send_charge_now",
            side_effect=RuntimeError("unexpected"),
        ):
            result = runner.invoke(
                app,
                [
                    "-j",
                    "--auth-file",
                    str(valid_token_file),
                    "electric",
                    "charge-now",
                    "--vin",
                    "VIN1234567890",
                ],
            )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "unknown_error"
