"""Unit tests for tyta/cli/render.py."""

from __future__ import annotations

import io
import json

import pytest
from rich.console import Console

from tyta.cli import render as _render_module
from tyta.core import envelope as env


def _make_stdout_console() -> Console:
    return Console(file=io.StringIO(), highlight=False, markup=True)


def _make_stderr_console() -> Console:
    return Console(file=io.StringIO(), stderr=True, highlight=False, markup=True)


def _capture_render_output(
    envelope: dict, command: str, config: dict | None = None
) -> tuple[str, str]:
    """Call render_output in human mode, capturing stdout and stderr."""
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    orig_console = _render_module._console
    orig_err_console = _render_module._err_console
    _render_module._console = Console(file=stdout_buf, highlight=False, markup=True, width=200)
    _render_module._err_console = Console(file=stderr_buf, highlight=False, markup=True, width=200)
    try:
        _render_module.render_output(envelope, json_mode=False, command=command, config=config)
    finally:
        _render_module._console = orig_console
        _render_module._err_console = orig_err_console
    return stdout_buf.getvalue(), stderr_buf.getvalue()


def _capture_render_error(envelope: dict) -> tuple[str, str]:
    """Call render_error in human mode, capturing stdout and stderr."""
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    orig_console = _render_module._console
    orig_err_console = _render_module._err_console
    _render_module._console = Console(file=stdout_buf, highlight=False, markup=True, width=200)
    _render_module._err_console = Console(file=stderr_buf, highlight=False, markup=True, width=200)
    try:
        with pytest.raises(SystemExit) as exc_info:
            _render_module.render_error(envelope, json_mode=False)
        assert exc_info.value.code == 1
    finally:
        _render_module._console = orig_console
        _render_module._err_console = orig_err_console
    return stdout_buf.getvalue(), stderr_buf.getvalue()


# ---------------------------------------------------------------------------
# JSON mode tests
# ---------------------------------------------------------------------------


class TestJSONMode:
    def test_render_output_json_mode_produces_valid_json(self, capsys):
        envelope = env.ok({"foo": "bar"})
        _render_module.render_output(envelope, json_mode=True, command="auth status")
        captured = capsys.readouterr()
        parsed = json.loads(captured.out)
        assert parsed["ok"] is True
        assert parsed["data"]["foo"] == "bar"

    def test_render_error_json_mode_produces_valid_json(self, capsys):
        envelope = env.error("not_authenticated", "Not authenticated.")
        with pytest.raises(SystemExit) as exc_info:
            _render_module.render_error(envelope, json_mode=True)
        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        parsed = json.loads(captured.out)
        assert parsed["ok"] is False
        assert parsed["error"]["code"] == "not_authenticated"

    def test_render_output_json_mode_includes_warnings(self, capsys):
        envelope = env.ok({"x": 1}, warnings=["something happened"])
        _render_module.render_output(envelope, json_mode=True, command="status")
        captured = capsys.readouterr()
        parsed = json.loads(captured.out)
        assert "something happened" in parsed["warnings"]


# ---------------------------------------------------------------------------
# Human mode — auth commands
# ---------------------------------------------------------------------------


class TestHumanModeAuth:
    def test_auth_login_stdout_not_json(self):
        envelope = env.ok({"username": "user@example.com", "expires_at": "2026-12-31T00:00:00Z"})
        stdout, stderr = _capture_render_output(envelope, "auth login")
        assert not stdout.strip().startswith("{")
        assert "user@example.com" in stdout

    def test_auth_logout_shows_message(self):
        envelope = env.ok({"message": "Logged out successfully."})
        stdout, _ = _capture_render_output(envelope, "auth logout")
        assert "Logged out" in stdout

    def test_auth_status_shows_username(self):
        envelope = env.ok(
            {
                "authenticated": True,
                "username": "user@example.com",
                "expires_at": "2026-12-31T00:00:00Z",
                "expired": False,
            }
        )
        stdout, _ = _capture_render_output(envelope, "auth status")
        assert "user@example.com" in stdout

    def test_auth_status_unauthenticated(self):
        envelope = env.ok(
            {
                "authenticated": False,
                "username": None,
                "expires_at": None,
                "expired": None,
            }
        )
        stdout, _ = _capture_render_output(envelope, "auth status")
        # Null values should show em dash
        assert "\u2014" in stdout


# ---------------------------------------------------------------------------
# Human mode — vehicles
# ---------------------------------------------------------------------------


class TestHumanModeVehicles:
    def test_vehicles_list_shows_vin(self):
        envelope = env.ok(
            {
                "vehicles": [
                    {
                        "vin": "VIN1234567890ABC",
                        "nickname": "My Car",
                        "model_name": "Corolla",
                        "model_year": "2023",
                        "color": "White",
                        "brand": "TOYOTA",
                        "fuel_type": "Hybrid",
                        "ev_vehicle": False,
                    }
                ]
            }
        )
        stdout, _ = _capture_render_output(envelope, "vehicles list")
        assert "VIN1234567890ABC" in stdout

    def test_vehicles_list_empty(self):
        envelope = env.ok({"vehicles": []})
        stdout, _ = _capture_render_output(envelope, "vehicles list")
        assert "No vehicles" in stdout

    def test_vehicles_use_shows_message(self):
        envelope = env.ok({"message": "Default VIN set to 'VIN123'."})
        stdout, _ = _capture_render_output(envelope, "vehicles use")
        assert "Default VIN set" in stdout


# ---------------------------------------------------------------------------
# Human mode — warnings go to stderr
# ---------------------------------------------------------------------------


class TestHumanModeWarnings:
    def test_warnings_go_to_stderr_not_stdout(self):
        envelope = env.ok(
            {"authenticated": True, "username": "u@e.com"}, warnings=["auto-selected VIN X"]
        )
        stdout, stderr = _capture_render_output(envelope, "auth status")
        assert "auto-selected VIN X" not in stdout
        assert "auto-selected VIN X" in stderr

    def test_no_warnings_no_stderr_warning_text(self):
        envelope = env.ok({"message": "Logged out successfully."})
        _, stderr = _capture_render_output(envelope, "auth logout")
        assert "Warning" not in stderr


# ---------------------------------------------------------------------------
# Human mode — errors go to stderr, nothing to stdout
# ---------------------------------------------------------------------------


class TestHumanModeErrors:
    def test_error_nothing_on_stdout(self):
        envelope = env.error("not_authenticated", "Not authenticated.")
        stdout, stderr = _capture_render_error(envelope)
        assert stdout.strip() == ""

    def test_error_something_on_stderr(self):
        envelope = env.error("not_authenticated", "Not authenticated.")
        _, stderr = _capture_render_error(envelope)
        assert len(stderr.strip()) > 0

    def test_error_code_shown_in_stderr(self):
        envelope = env.error("api_error", "Toyota API error.")
        _, stderr = _capture_render_error(envelope)
        assert "api_error" in stderr

    def test_error_message_shown_in_stderr(self):
        envelope = env.error("api_error", "Toyota API error occurred.")
        _, stderr = _capture_render_error(envelope)
        assert "Toyota API error occurred" in stderr


# ---------------------------------------------------------------------------
# Human mode — null values render as em dash
# ---------------------------------------------------------------------------


class TestNullRendering:
    def test_null_rendered_as_em_dash(self):
        assert _render_module._val(None) == "\u2014"

    def test_non_null_rendered_as_string(self):
        assert _render_module._val("hello") == "hello"
        assert _render_module._val(42) == "42"


# ---------------------------------------------------------------------------
# Human mode — electric
# ---------------------------------------------------------------------------


class TestHumanModeElectric:
    def test_electric_status_shows_battery(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "electric_status": {
                    "battery_level": 80,
                    "charging_status": "Charging",
                    "ev_range": "200 km",
                    "charge_completion_time": None,
                    "last_updated": "2026-03-24T10:00:00Z",
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "electric status")
        assert "80" in stdout

    def test_electric_refresh_renders_success_and_12v_warning(self):
        envelope = env.ok({"vin": "VIN123", "status": "queued"})
        stdout, stderr = _capture_render_output(envelope, "electric refresh")
        # Success message on stdout
        assert len(stdout.strip()) > 0
        # 12V warning on stderr
        assert "12V" in stderr

    def test_electric_charge_now(self):
        envelope = env.ok({"vin": "VIN123", "status": "queued"})
        stdout, _ = _capture_render_output(envelope, "electric charge-now")
        assert "Charge" in stdout


# ---------------------------------------------------------------------------
# Human mode — climate (Phase 13 enhancements)
# ---------------------------------------------------------------------------


class TestHumanModeClimateEnhanced:
    def test_climate_status_shows_current_temp(self):
        """Climate status renders current temperature."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "climate_status": {
                    "status": True,
                    "type": "AC",
                    "currentTemperature": {
                        "value": 22.0,
                        "unit": "C",
                        "timestamp": "2026-03-23T10:00:00Z",
                    },
                    "targetTemperature": {"value": 20.0, "unit": "C"},
                    "startedAt": "2026-03-23T09:55:00Z",
                    "duration": 10,
                    "options": {"frontDefogger": False, "rearDefogger": True},
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "climate status")
        assert "22.0" in stdout
        assert "Current Temp" in stdout

    def test_climate_status_shows_target_temp(self):
        """Climate status renders target temperature."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "climate_status": {
                    "status": True,
                    "type": "AC",
                    "currentTemperature": None,
                    "targetTemperature": {"value": 20.0, "unit": "C"},
                    "startedAt": None,
                    "duration": None,
                    "options": None,
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "climate status")
        assert "20.0" in stdout
        assert "Target Temp" in stdout

    def test_climate_status_shows_started_at(self):
        """Climate status renders started_at formatted timestamp."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "climate_status": {
                    "status": True,
                    "type": "AC",
                    "currentTemperature": None,
                    "targetTemperature": None,
                    "startedAt": "2026-03-23T09:55:00Z",
                    "duration": 15,
                    "options": None,
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "climate status")
        assert "Started At" in stdout
        assert "23 Mar 2026" in stdout

    def test_climate_status_shows_duration(self):
        """Climate status renders duration in minutes."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "climate_status": {
                    "status": True,
                    "type": "AC",
                    "currentTemperature": None,
                    "targetTemperature": None,
                    "startedAt": None,
                    "duration": 15,
                    "options": None,
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "climate status")
        assert "15" in stdout
        assert "Duration" in stdout

    def test_climate_status_shows_defoggers(self):
        """Climate status renders front and rear defogger state."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "climate_status": {
                    "status": True,
                    "type": "AC",
                    "currentTemperature": None,
                    "targetTemperature": None,
                    "startedAt": None,
                    "duration": None,
                    "options": {"frontDefogger": False, "rearDefogger": True},
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "climate status")
        assert "Front Defogger" in stdout
        assert "Rear Defogger" in stdout
        assert "On" in stdout

    def test_climate_settings_shows_ac_operations(self):
        """Climate settings renders AC operations panels."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "climate_settings": {
                    "settingsOn": True,
                    "temperature": 20.0,
                    "temperatureUnit": "C",
                    "minTemp": 16.0,
                    "maxTemp": 32.0,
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
        )
        stdout, _ = _capture_render_output(envelope, "climate settings")
        assert "Defrost" in stdout
        assert "Front Defrost" in stdout
        assert "Rear Defrost" in stdout

    def test_climate_settings_no_ac_operations(self):
        """Climate settings renders without AC operations when list is empty."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "climate_settings": {
                    "settingsOn": True,
                    "temperature": 20.0,
                    "temperatureUnit": "C",
                    "minTemp": 16.0,
                    "maxTemp": 32.0,
                    "acOperations": [],
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "climate settings")
        assert "Climate Settings" in stdout


# ---------------------------------------------------------------------------
# Human mode — status command (4 sections)
# ---------------------------------------------------------------------------


class TestHumanModeStatus:
    def test_status_shows_all_sections(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "telemetry": {"fuel_level": 80},
                "location": {"latitude": 52.3},
                "lock_status": {"locked": True},
                "health": {"warnings": []},
            }
        )
        stdout, _ = _capture_render_output(envelope, "status")
        assert "Telemetry" in stdout
        assert "Location" in stdout
        assert "Lock Status" in stdout
        assert "Health" in stdout

    def test_status_null_sections_show_not_available(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "telemetry": None,
                "location": None,
                "lock_status": None,
                "health": None,
            }
        )
        stdout, _ = _capture_render_output(envelope, "status")
        assert "Not available" in stdout

    def test_status_shows_caution_count(self):
        """Caution count from remote_status is rendered in the Lock Status panel."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "telemetry": None,
                "location": None,
                "remote_status": {
                    "vehicleStatus": [],
                    "cautionOverallCount": 3,
                    "occurrenceDate": None,
                },
                "health": None,
            }
        )
        stdout, _ = _capture_render_output(envelope, "status")
        assert "3" in stdout
        assert "Caution" in stdout

    def test_status_shows_occurrence_date(self):
        """Occurrence date from remote_status is rendered in the Lock Status panel."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "telemetry": None,
                "location": None,
                "remote_status": {
                    "vehicleStatus": [],
                    "cautionOverallCount": 0,
                    "occurrenceDate": "2026-03-23T10:00:00Z",
                },
                "health": None,
            }
        )
        stdout, _ = _capture_render_output(envelope, "status")
        assert "Occurrence" in stdout
        # Human format includes the date
        assert "23 Mar 2026" in stdout

    def test_status_occurrence_date_iso_format(self):
        """Occurrence date respects iso date_format config."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "telemetry": None,
                "location": None,
                "remote_status": {
                    "vehicleStatus": [],
                    "cautionOverallCount": None,
                    "occurrenceDate": "2026-03-23T10:00:00Z",
                },
                "health": None,
            }
        )
        stdout, _ = _capture_render_output(envelope, "status", config={"date_format": "iso"})
        assert "2026-03-23" in stdout


# ---------------------------------------------------------------------------
# Human mode — trips
# ---------------------------------------------------------------------------


class TestHumanModeTrips:
    def test_trips_list_empty(self):
        envelope = env.ok({"vin": "VIN123", "trips": {"payload": {"trips": []}}})
        stdout, _ = _capture_render_output(envelope, "trips list")
        assert "No trips found" in stdout

    def test_trips_list_with_data(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trips": {
                    "payload": {
                        "trips": [
                            {
                                "summary": {
                                    "startTs": "2026-03-24T07:39:09Z",
                                    "duration": 1532,
                                    "length": 7956,
                                    "startLat": 59.4427,
                                    "startLon": 24.7646,
                                    "endLat": 59.4157,
                                    "endLon": 24.7269,
                                },
                                "scores": {"global": 73},
                            }
                        ]
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips list")
        # Default date_format is "human" → renders as "24 Mar 2026, HH:MM UTC"
        assert "24 Mar 2026" in stdout

    def test_trips_list_with_data_iso_format(self):
        """Config date_format=iso passes the timestamp through unchanged."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trips": {
                    "payload": {
                        "trips": [
                            {
                                "summary": {
                                    "startTs": "2026-03-24T07:39:09Z",
                                    "duration": 1532,
                                    "length": 7956,
                                    "startLat": 59.4427,
                                    "startLon": 24.7646,
                                    "endLat": 59.4157,
                                    "endLon": 24.7269,
                                },
                                "scores": {"global": 73},
                            }
                        ]
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips list", config={"date_format": "iso"})
        assert "2026-03-24" in stdout

    def test_trips_list_routes_note(self):
        """When trips include route waypoints, the --json hint line is shown."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trips": {
                    "payload": {
                        "trips": [
                            {
                                "id": "trip-uuid-1",
                                "summary": {
                                    "startTs": "2026-03-24T07:39:09Z",
                                    "duration": 600,
                                    "length": 5000,
                                    "startLat": 59.0,
                                    "startLon": 24.0,
                                    "endLat": 59.1,
                                    "endLon": 24.1,
                                },
                                "scores": {"global": 80},
                                "route": [
                                    {
                                        "lat": 59.0,
                                        "lon": 24.0,
                                        "isEv": True,
                                        "highway": False,
                                        "overspeed": False,
                                    },
                                ],
                            }
                        ]
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips list")
        assert "--json" in stdout

    def test_trips_list_route_column_shown_when_routes_present(self):
        """When route waypoints are present, a Route column is added to the table."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trips": {
                    "payload": {
                        "trips": [
                            {
                                "id": "trip-uuid-2",
                                "summary": {
                                    "startTs": "2026-03-24T08:00:00Z",
                                    "duration": 300,
                                    "length": 3000,
                                    "startLat": 59.0,
                                    "startLon": 24.0,
                                    "endLat": 59.05,
                                    "endLon": 24.05,
                                },
                                "scores": {"global": 90},
                                "route": [
                                    {
                                        "lat": 59.0,
                                        "lon": 24.0,
                                        "isEv": False,
                                        "highway": True,
                                        "overspeed": False,
                                    },
                                    {
                                        "lat": 59.02,
                                        "lon": 24.02,
                                        "isEv": False,
                                        "highway": True,
                                        "overspeed": True,
                                    },
                                ],
                            }
                        ]
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips list")
        assert "Route" in stdout
        # Route summary includes EV/HW/OS percentages
        assert "HW" in stdout

    def test_trips_list_no_route_column_without_routes(self):
        """When no route waypoints are present, no Route column is shown."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trips": {
                    "payload": {
                        "trips": [
                            {
                                "id": "trip-uuid-3",
                                "summary": {
                                    "startTs": "2026-03-24T09:00:00Z",
                                    "duration": 120,
                                    "length": 1000,
                                    "startLat": 59.0,
                                    "startLon": 24.0,
                                    "endLat": 59.01,
                                    "endLon": 24.01,
                                },
                                "scores": {"global": 70},
                            }
                        ]
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips list")
        assert "Route" not in stdout
        assert "--json" not in stdout

    def test_trips_show_renders_summary(self):
        """_render_trips_show displays summary fields."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trip_id": "trip-uuid-1",
                "trip": {
                    "payload": {
                        "summary": {
                            "startTs": "2026-03-24T07:39:09Z",
                            "endTs": "2026-03-24T08:05:00Z",
                            "duration": 1551,
                            "length": 8200,
                            "maxSpeed": 90,
                            "averageSpeed": 55,
                            "countries": ["EE"],
                            "nightTrip": False,
                            "fuelConsumption": 5.4,
                            "lengthHighway": 4100,
                            "lengthOverspeed": 0,
                        },
                        "scores": {"global": 78, "acceleration": 80, "braking": 76, "advice": 85},
                        "hdc": None,
                        "behaviours": [],
                        "route": [],
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips show")
        assert "Trip Summary" in stdout
        assert "90" in stdout  # maxSpeed
        assert "EE" in stdout  # country

    def test_trips_show_renders_scores(self):
        """_render_trips_show displays scores panel."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trip_id": "trip-uuid-1",
                "trip": {
                    "payload": {
                        "summary": {
                            "startTs": "2026-03-24T07:39:09Z",
                            "endTs": "2026-03-24T08:05:00Z",
                            "duration": 1551,
                            "length": 8200,
                        },
                        "scores": {"global": 78, "acceleration": 80, "braking": 76, "advice": 85},
                        "hdc": None,
                        "behaviours": [],
                        "route": [],
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips show")
        assert "Scores" in stdout
        assert "78" in stdout  # global score

    def test_trips_show_renders_hdc(self):
        """_render_trips_show displays HDC panel when HDC data is present."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trip_id": "trip-uuid-1",
                "trip": {
                    "payload": {
                        "summary": {
                            "startTs": "2026-03-24T07:39:09Z",
                            "endTs": "2026-03-24T08:05:00Z",
                            "duration": 1551,
                            "length": 8200,
                        },
                        "scores": {},
                        "hdc": {
                            "evTime": 600,
                            "evDistance": 3000,
                            "chargeTime": 0,
                            "chargeDist": 0,
                            "ecoTime": 900,
                            "ecoDist": 4000,
                            "powerTime": 51,
                            "powerDist": 1200,
                        },
                        "behaviours": [],
                        "route": [],
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips show")
        assert "HDC" in stdout

    def test_trips_show_renders_route_breakdown(self):
        """_render_trips_show displays route breakdown when waypoints are present."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trip_id": "trip-uuid-1",
                "trip": {
                    "payload": {
                        "summary": {
                            "startTs": "2026-03-24T07:39:09Z",
                            "endTs": "2026-03-24T08:05:00Z",
                            "duration": 1551,
                            "length": 8200,
                        },
                        "scores": {},
                        "hdc": None,
                        "behaviours": [],
                        "route": [
                            {
                                "lat": 59.0,
                                "lon": 24.0,
                                "isEv": True,
                                "highway": False,
                                "overspeed": False,
                            },
                            {
                                "lat": 59.01,
                                "lon": 24.01,
                                "isEv": True,
                                "highway": True,
                                "overspeed": False,
                            },
                            {
                                "lat": 59.02,
                                "lon": 24.02,
                                "isEv": False,
                                "highway": True,
                                "overspeed": True,
                            },
                            {
                                "lat": 59.03,
                                "lon": 24.03,
                                "isEv": False,
                                "highway": False,
                                "overspeed": False,
                            },
                        ],
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips show")
        assert "Route Breakdown" in stdout
        assert "Total Waypoints" in stdout
        assert "4" in stdout  # total waypoints

    def test_trips_show_renders_behaviours(self):
        """_render_trips_show displays behaviours table when present."""
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trip_id": "trip-uuid-1",
                "trip": {
                    "payload": {
                        "summary": {
                            "startTs": "2026-03-24T07:39:09Z",
                            "endTs": "2026-03-24T08:05:00Z",
                            "duration": 1551,
                            "length": 8200,
                        },
                        "scores": {},
                        "hdc": None,
                        "behaviours": [
                            {
                                "ts": "2026-03-24T07:45:00Z",
                                "type": "harsh_braking",
                                "coachingMsgParams": [
                                    {"name": "speed", "value": 85, "unit": "km/h"}
                                ],
                            }
                        ],
                        "route": [],
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips show")
        assert "Behaviours" in stdout
        assert "harsh_braking" in stdout

    def test_trips_summary_shows_period(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "period": "month",
                "summary": {
                    "from_date": "2026-03-01",
                    "to_date": "2026-03-31",
                    "total_trips": 12,
                    "total_distance": "300 km",
                    "total_duration": "5h",
                    "average_score": 88,
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips summary")
        assert "month" in stdout.lower() or "Trip Summary" in stdout


# ---------------------------------------------------------------------------
# Human mode — config renderers
# ---------------------------------------------------------------------------


class TestHumanModeConfig:
    def test_config_show_renders_table(self):
        envelope = env.ok(
            {
                "config": {
                    "default_vin": None,
                    "date_format": "human",
                    "distance_unit": "km",
                }
            }
        )
        stdout, _ = _capture_render_output(envelope, "config show")
        assert "date_format" in stdout
        assert "distance_unit" in stdout

    def test_config_set_renders_key_value(self):
        envelope = env.ok(
            {"key": "date_format", "value": "iso", "message": "Set date_format = iso"}
        )
        stdout, _ = _capture_render_output(envelope, "config set")
        assert "date_format" in stdout
        assert "iso" in stdout


# ---------------------------------------------------------------------------
# Config-aware formatting
# ---------------------------------------------------------------------------


class TestConfigAwareFormatting:
    def test_auth_login_iso_date_format(self):
        envelope = env.ok({"username": "u@e.com", "expires_at": "2026-12-31T00:00:00Z"})
        stdout, _ = _capture_render_output(envelope, "auth login", config={"date_format": "iso"})
        assert "2026-12-31T00:00:00Z" in stdout

    def test_auth_login_human_date_format(self):
        envelope = env.ok({"username": "u@e.com", "expires_at": "2026-12-31T00:00:00Z"})
        stdout, _ = _capture_render_output(envelope, "auth login", config={"date_format": "human"})
        assert "31 Dec 2026" in stdout

    def test_trips_list_distance_in_miles(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trips": {
                    "payload": {
                        "trips": [
                            {
                                "summary": {
                                    "startTs": "2026-03-24T07:39:09Z",
                                    "duration": 600,
                                    "length": 10000,
                                    "startLat": 59.0,
                                    "startLon": 24.0,
                                    "endLat": 59.1,
                                    "endLon": 24.1,
                                },
                                "scores": {"global": 80},
                            }
                        ]
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips list", config={"distance_unit": "mi"})
        assert "mi" in stdout

    def test_trips_list_distance_in_km(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "trips": {
                    "payload": {
                        "trips": [
                            {
                                "summary": {
                                    "startTs": "2026-03-24T07:39:09Z",
                                    "duration": 600,
                                    "length": 10000,
                                    "startLat": 59.0,
                                    "startLon": 24.0,
                                    "endLat": 59.1,
                                    "endLon": 24.1,
                                },
                                "scores": {"global": 80},
                            }
                        ]
                    }
                },
            }
        )
        stdout, _ = _capture_render_output(envelope, "trips list", config={"distance_unit": "km"})
        assert "km" in stdout


# ---------------------------------------------------------------------------
# Human mode — remote commands
# ---------------------------------------------------------------------------


class TestHumanModeRemote:
    def test_remote_lock_shows_message(self):
        envelope = env.ok({"status": "command_queued", "message": "Door Lock command sent."})
        stdout, _ = _capture_render_output(envelope, "remote lock")
        assert "Door Lock" in stdout or "command" in stdout.lower()

    def test_remote_headlights_on(self):
        envelope = env.ok({"status": "command_queued", "message": "Headlight On command sent."})
        stdout, _ = _capture_render_output(envelope, "remote headlights on")
        assert len(stdout.strip()) > 0

    def test_remote_hazard_off(self):
        envelope = env.ok({"status": "command_queued", "message": "Hazard Off command sent."})
        stdout, _ = _capture_render_output(envelope, "remote hazard off")
        assert len(stdout.strip()) > 0


# ---------------------------------------------------------------------------
# Human mode — vehicles capabilities / features / subscriptions
# ---------------------------------------------------------------------------


class TestHumanModeVehicleInfo:
    def test_capabilities_true_only_shows_flags(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "extended_capabilities": {"climateCapable": True, "hornCapable": False},
                "remote_service_capabilities": {"dlockUnlockCapable": True},
            }
        )
        stdout, _ = _capture_render_output(envelope, "vehicles capabilities")
        assert "Hardware Capabilities" in stdout
        assert "Remote Service Capabilities" in stdout
        assert "climateCapable" in stdout

    def test_capabilities_empty_shows_no_flags(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "extended_capabilities": {},
                "remote_service_capabilities": {},
            }
        )
        stdout, _ = _capture_render_output(envelope, "vehicles capabilities")
        assert "No flags" in stdout

    def test_features_shows_flags(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "features": {"recentTrip": True, "drivePulse": True},
            }
        )
        stdout, _ = _capture_render_output(envelope, "vehicles features")
        assert "Connected Services" in stdout
        assert "recentTrip" in stdout

    def test_features_empty(self):
        envelope = env.ok({"vin": "VIN123", "features": {}})
        stdout, _ = _capture_render_output(envelope, "vehicles features")
        assert "No features" in stdout

    def test_subscriptions_shows_table(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "subscriptions": [
                    {
                        "productName": "Safety Connect",
                        "status": "ACTIVE",
                        "subscriptionStartDate": "2023-01-01",
                        "subscriptionEndDate": "2024-01-01",
                        "autoRenew": True,
                        "subscriptionRemainingDays": 30,
                    }
                ],
            }
        )
        stdout, _ = _capture_render_output(envelope, "vehicles subscriptions")
        assert "Safety Connect" in stdout
        assert "ACTIVE" in stdout

    def test_subscriptions_empty(self):
        envelope = env.ok({"vin": "VIN123", "subscriptions": []})
        stdout, _ = _capture_render_output(envelope, "vehicles subscriptions")
        assert "No subscriptions" in stdout

    def test_subscriptions_date_formatting_human(self):
        envelope = env.ok(
            {
                "vin": "VIN123",
                "subscriptions": [
                    {
                        "productName": "Drive Connect",
                        "status": "ACTIVE",
                        "subscriptionStartDate": "2023-06-15",
                        "subscriptionEndDate": "2024-06-15",
                        "autoRenew": False,
                        "subscriptionRemainingDays": 60,
                    }
                ],
            }
        )
        stdout, _ = _capture_render_output(
            envelope, "vehicles subscriptions", config={"date_format": "human"}
        )
        # human format for date "2023-06-15" → "15 Jun 2023, ..."
        assert "Jun" in stdout or "2023" in stdout
