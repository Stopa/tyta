"""Smoke tests for human-readable CLI output (no --json flag).

Verifies that:
- exit_code == 0 for successful commands
- stdout is non-empty
- stdout does NOT start with '{' (i.e., not raw JSON)

These tests confirm that the default output mode is human-readable rich text.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx
from typer.testing import CliRunner

from tyta.cli.main import app
from tyta.core.client import API_BASE_URL

runner = CliRunner()

SAMPLE_VIN = "VIN1234567890ABC"

SAMPLE_VEHICLE = {
    "vin": SAMPLE_VIN,
    "nickName": "My Toyota",
    "modelName": "Corolla",
    "modelYear": "2023",
    "color": "White",
    "brand": "TOYOTA",
    "fuelType": "Hybrid",
    "evVehicle": False,
}

SAMPLE_ELECTRIC_STATUS = {
    "status": "OK",
    "payload": {
        "batteryLevel": 80,
        "chargeType": "AC",
        "charginStatus": "Charging",
        "evRange": 200,
        "plugStatus": 1,
        "remainingChargeTime": None,
        "lastUpdated": "2026-03-24T10:00:00Z",
    },
}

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
        "vin": SAMPLE_VIN,
    },
}

SAMPLE_REMOTE_STATUS = {
    "status": "OK",
    "payload": {
        "vehicleStatus": [],
        "telemetry": {"odo": {"unit": "km", "value": 12345.0}},
        "occurrenceDate": "2026-03-23T10:00:00Z",
        "cautionOverallCount": 0,
    },
}

SAMPLE_HEALTH = {
    "status": "OK",
    "payload": {
        "vin": SAMPLE_VIN,
        "warning": [],
        "quantityOfEngOilIcon": [],
        "wnglastUpdTime": "2026-03-23T10:00:00Z",
    },
}

SAMPLE_CLIMATE_STATUS = {
    "status": "OK",
    "payload": {
        "status": "running",
        "currentTemperature": {"value": 22.0, "unit": "C"},
        "targetTemperature": {"value": 20.0, "unit": "C"},
        "startedAt": "2026-03-24T10:00:00Z",
        "duration": 10,
        "heatingOptions": {"frontDefroster": "off", "rearDefogger": "off"},
    },
}

SAMPLE_CLIMATE_SETTINGS = {
    "status": "OK",
    "payload": {
        "duration": 10,
        "temperature": {"value": 20.0, "unit": "C"},
        "heatingOptions": {"frontDefroster": "off", "rearDefogger": "off"},
    },
}

FAKE_ID_TOKEN = (
    "eyJhbGciOiAiUlMyNTYiLCAidHlwIjogIkpXVCJ9"
    ".eyJ1dWlkIjogInRlc3QtdXVpZC1mcm9tLWp3dCIsICJzdWIiOiAidGVzdEBleGFtcGxlLmNvbSJ9"
    ".ZmFrZXNpZ25hdHVyZQ"
)


def _is_human(result) -> bool:
    """Returns True if stdout is non-empty and does not start with '{'."""
    return result.stdout.strip() != "" and not result.stdout.strip().startswith("{")


# ---------------------------------------------------------------------------
# Auth commands
# ---------------------------------------------------------------------------


class TestAuthHumanOutput:
    def test_auth_status_human_output(self, tmp_auth_path: Path) -> None:
        result = runner.invoke(app, ["--auth-file", str(tmp_auth_path), "auth", "status"])
        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"

    def test_auth_logout_already_logged_out_human_output(self, tmp_auth_path: Path) -> None:
        result = runner.invoke(app, ["--auth-file", str(tmp_auth_path), "auth", "logout"])
        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"

    def test_auth_login_human_output(
        self, tmp_auth_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from datetime import datetime, timedelta, timezone

        monkeypatch.setenv("TOYOTA_USERNAME", "user@example.com")
        monkeypatch.setenv("TOYOTA_PASSWORD", "secret")

        with patch(
            "tyta.core.auth._full_auth_flow",
            new=AsyncMock(
                return_value={
                    "username": "user@example.com",
                    "access_token": "tok",
                    "refresh_token": "rtok",
                    "uuid": "uuid-abc",
                    "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                }
            ),
        ):
            result = runner.invoke(app, ["--auth-file", str(tmp_auth_path), "auth", "login"])

        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"


# ---------------------------------------------------------------------------
# Vehicles commands
# ---------------------------------------------------------------------------


class TestVehiclesHumanOutput:
    def test_vehicles_list_human_output(self, valid_token_file: Path) -> None:
        with respx.mock:
            respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
                return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
            )
            result = runner.invoke(app, ["--auth-file", str(valid_token_file), "vehicles", "list"])

        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"

    def test_vehicles_use_human_output(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        with respx.mock:
            respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
                return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
            )
            result = runner.invoke(
                app,
                [
                    "--auth-file",
                    str(valid_token_file),
                    "--config-file",
                    str(tmp_config_path),
                    "vehicles",
                    "use",
                    SAMPLE_VIN,
                ],
            )

        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"


# ---------------------------------------------------------------------------
# Status command
# ---------------------------------------------------------------------------


class TestStatusHumanOutput:
    def test_status_human_output(self, valid_token_file: Path) -> None:
        with respx.mock:
            respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
                return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
            )
            respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
                return_value=httpx.Response(200, json=SAMPLE_TELEMETRY)
            )
            respx.get(f"{API_BASE_URL}/v1/location").mock(
                return_value=httpx.Response(200, json=SAMPLE_LOCATION)
            )
            respx.get(f"{API_BASE_URL}/v1/vehicle/status").mock(
                return_value=httpx.Response(200, json=SAMPLE_REMOTE_STATUS)
            )
            respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
                return_value=httpx.Response(200, json=SAMPLE_HEALTH)
            )
            result = runner.invoke(
                app,
                ["--auth-file", str(valid_token_file), "status", "--vin", SAMPLE_VIN],
            )

        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"


# ---------------------------------------------------------------------------
# Electric commands
# ---------------------------------------------------------------------------


class TestElectricHumanOutput:
    def _mock_vehicles(self):
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )

    def test_electric_status_human_output(self, valid_token_file: Path) -> None:
        with respx.mock:
            self._mock_vehicles()
            respx.get(f"{API_BASE_URL}/v1/global/remote/electric/status").mock(
                return_value=httpx.Response(200, json=SAMPLE_ELECTRIC_STATUS)
            )
            result = runner.invoke(
                app,
                ["--auth-file", str(valid_token_file), "electric", "status", "--vin", SAMPLE_VIN],
            )

        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"

    def test_electric_refresh_12v_warning_appears_exactly_once(
        self, valid_token_file: Path
    ) -> None:
        """12V battery warning must appear exactly once in combined output (not duplicated)."""
        _refresh_return = {
            "status": "command_queued",
            "message": "Real-time EV status refresh requested. The vehicle may take a moment to respond.",
        }
        with (
            patch(
                "tyta.core.electric.refresh_electric_realtime_status",
                new=AsyncMock(return_value=_refresh_return),
            ),
            respx.mock,
        ):
            self._mock_vehicles()
            result = runner.invoke(
                app,
                [
                    "--auth-file",
                    str(valid_token_file),
                    "electric",
                    "refresh",
                    "--vin",
                    SAMPLE_VIN,
                ],
            )

        assert result.exit_code == 0, result.output
        # The CliRunner mixes stdout and stderr into result.output.
        # Rich may line-wrap long text; "12V" is short and won't be split across lines.
        # The warning panel must appear exactly once — not duplicated.
        count = result.output.count("12V")
        assert count == 1, (
            f"Expected '12V' warning exactly once in combined output, found {count} times.\n"
            f"output={result.output!r}"
        )


# ---------------------------------------------------------------------------
# Climate commands
# ---------------------------------------------------------------------------


class TestClimateHumanOutput:
    def _mock_vehicles(self):
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )

    def test_climate_status_human_output(self, valid_token_file: Path) -> None:
        with respx.mock:
            self._mock_vehicles()
            respx.get(f"{API_BASE_URL}/v1/vehicle/climate-status").mock(
                return_value=httpx.Response(200, json=SAMPLE_CLIMATE_STATUS)
            )
            result = runner.invoke(
                app,
                [
                    "--auth-file",
                    str(valid_token_file),
                    "climate",
                    "status",
                    "--vin",
                    SAMPLE_VIN,
                ],
            )

        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"

    def test_climate_settings_human_output(self, valid_token_file: Path) -> None:
        with respx.mock:
            self._mock_vehicles()
            respx.get(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
                return_value=httpx.Response(200, json=SAMPLE_CLIMATE_SETTINGS)
            )
            result = runner.invoke(
                app,
                [
                    "--auth-file",
                    str(valid_token_file),
                    "climate",
                    "settings",
                    "--vin",
                    SAMPLE_VIN,
                ],
            )

        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"


# ---------------------------------------------------------------------------
# Config commands
# ---------------------------------------------------------------------------


class TestConfigHumanOutput:
    def test_config_show_human_output(self, tmp_config_path: Path) -> None:
        result = runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "show"],
        )
        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"
        assert "date_format" in result.stdout

    def test_config_set_date_format_human_output(self, tmp_config_path: Path) -> None:
        result = runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "set", "date_format", "iso"],
        )
        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"
        assert "date_format" in result.stdout

    def test_config_set_distance_unit_human_output(self, tmp_config_path: Path) -> None:
        result = runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "set", "distance_unit", "mi"],
        )
        assert result.exit_code == 0, result.output
        assert _is_human(result), f"Expected human output, got: {result.stdout!r}"

    def test_config_set_invalid_key_exits_1(self, tmp_config_path: Path) -> None:
        result = runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "set", "unknown_key", "val"],
        )
        assert result.exit_code == 1

    def test_config_set_invalid_date_format_value_exits_1(self, tmp_config_path: Path) -> None:
        result = runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "set", "date_format", "invalid"],
        )
        assert result.exit_code == 1

    def test_config_set_persists_to_file(self, tmp_config_path: Path) -> None:
        import json

        runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "set", "date_format", "iso"],
        )
        data = json.loads(tmp_config_path.read_text())
        assert data["date_format"] == "iso"

    def test_config_show_reflects_set_value(self, tmp_config_path: Path) -> None:
        runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "set", "distance_unit", "mi"],
        )
        result = runner.invoke(
            app,
            ["--config-file", str(tmp_config_path), "config", "show"],
        )
        assert result.exit_code == 0, result.output
        assert "mi" in result.stdout


# ---------------------------------------------------------------------------
# Error in human mode — nothing on stdout
# ---------------------------------------------------------------------------


class TestErrorHumanOutput:
    def test_error_produces_nothing_on_stdout(self, tmp_auth_path: Path) -> None:
        """An error in human mode must emit nothing to stdout."""
        result = runner.invoke(app, ["--auth-file", str(tmp_auth_path), "vehicles", "list"])
        assert result.exit_code == 1
        # stdout must be empty in human error mode
        assert result.stdout.strip() == "", f"Expected empty stdout, got: {result.stdout!r}"
