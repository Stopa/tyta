"""Tests for trips core and CLI."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
import respx
from httpx import Response
from typer.testing import CliRunner

from tyta.core.client import API_BASE_URL, ToyotaApiError, ToyotaClient
from tyta.core.trips import (
    VEHICLE_TRIPS_ENDPOINT,
    get_summary,
    get_trip,
    list_trips,
)

# ---------------------------------------------------------------------------
# Fixtures & helpers
# ---------------------------------------------------------------------------

ACCESS_TOKEN = "tok-trips-test"
UUID = "uuid-trips-test"
SAMPLE_VIN = "TRIPS0000000VIN01"

TRIPS_PAYLOAD = {
    "payload": {
        "from": "2026-02-21",
        "to": "2026-03-23",
        "trips": [
            {
                "id": "00000000-0000-0000-0000-000000000001",
                "category": 1,
                "summary": {
                    "startLat": 52.0,
                    "startLon": 4.0,
                    "startTs": "2026-03-01T10:00:00Z",
                    "endLat": 52.1,
                    "endLon": 4.1,
                    "endTs": "2026-03-01T10:30:00Z",
                    "length": 15000,
                    "duration": 1800,
                    "durationIdle": 120,
                    "countries": ["NL"],
                    "maxSpeed": 120.0,
                    "averageSpeed": 80.0,
                    "lengthOverspeed": 0,
                    "durationOverspeed": 0,
                    "lengthHighway": 10000,
                    "durationHighway": 900,
                    "nightTrip": False,
                    "fuelConsumption": None,
                },
                "route": None,
            }
        ],
        "summary": None,
        "_metadata": {
            "pagination": {
                "limit": 50,
                "offset": 0,
                "previousOffset": None,
                "nextOffset": None,
                "currentPage": 1,
                "totalCount": 1,
                "pageCount": 1,
            },
            "sortedBy": [],
        },
    },
    "status": 0,
}


def make_client() -> ToyotaClient:
    return ToyotaClient(access_token=ACCESS_TOKEN, uuid=UUID)


runner = CliRunner()


def run_trips(args: list, auth_file: Path, config_file: Path | None = None) -> object:
    """Invoke the trips CLI commands with auth and optional config file."""
    from tyta.cli.main import app

    base_args = ["-j", "--auth-file", str(auth_file)]
    if config_file is not None:
        base_args += ["--config-file", str(config_file)]
    return runner.invoke(app, base_args + ["trips"] + args, catch_exceptions=False)


# ---------------------------------------------------------------------------
# Core: list_trips
# ---------------------------------------------------------------------------


class TestListTrips:
    @respx.mock
    @pytest.mark.asyncio
    async def test_default_date_range(self) -> None:
        """Default range is today minus 30 days to today."""
        today = date.today()
        expected_from = (today - timedelta(days=30)).isoformat()
        expected_to = today.isoformat()

        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        result = await list_trips(client, vin=SAMPLE_VIN)

        assert route.called
        called_url = str(route.calls[0].request.url)
        assert f"from={expected_from}" in called_url
        assert f"to={expected_to}" in called_url
        assert "route=false" in called_url
        assert "summary=false" in called_url
        assert result == TRIPS_PAYLOAD

    @respx.mock
    @pytest.mark.asyncio
    async def test_custom_date_range(self) -> None:
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        from_date = date(2026, 1, 1)
        to_date = date(2026, 1, 31)
        await list_trips(client, vin=SAMPLE_VIN, from_date=from_date, to_date=to_date)

        called_url = str(route.calls[0].request.url)
        assert "from=2026-01-01" in called_url
        assert "to=2026-01-31" in called_url

    @respx.mock
    @pytest.mark.asyncio
    async def test_routes_flag(self) -> None:
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await list_trips(client, vin=SAMPLE_VIN, route=True)

        called_url = str(route.calls[0].request.url)
        assert "route=true" in called_url

    @respx.mock
    @pytest.mark.asyncio
    async def test_vin_in_header(self) -> None:
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await list_trips(client, vin=SAMPLE_VIN)

        assert route.calls[0].request.headers.get("vin") == SAMPLE_VIN

    @respx.mock
    @pytest.mark.asyncio
    async def test_api_error_propagates(self) -> None:
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(500, text="Internal Server Error")
        )

        client = make_client()
        with pytest.raises(ToyotaApiError):
            await list_trips(client, vin=SAMPLE_VIN)


# ---------------------------------------------------------------------------
# Core: get_summary — date range computation
# ---------------------------------------------------------------------------


class TestGetSummaryDateRanges:
    @respx.mock
    @pytest.mark.asyncio
    async def test_period_day(self) -> None:
        today = date.today()
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await get_summary(client, vin=SAMPLE_VIN, period="day")

        called_url = str(route.calls[0].request.url)
        assert f"from={today.isoformat()}" in called_url
        assert f"to={today.isoformat()}" in called_url
        assert "summary=true" in called_url

    @respx.mock
    @pytest.mark.asyncio
    async def test_period_week(self) -> None:
        today = date.today()
        days_since_monday = today.weekday()
        expected_from = today - timedelta(days=days_since_monday)
        expected_to = expected_from + timedelta(days=6)

        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await get_summary(client, vin=SAMPLE_VIN, period="week")

        called_url = str(route.calls[0].request.url)
        assert f"from={expected_from.isoformat()}" in called_url
        assert f"to={expected_to.isoformat()}" in called_url

    @respx.mock
    @pytest.mark.asyncio
    async def test_period_month(self) -> None:
        import calendar

        today = date.today()
        expected_from = today.replace(day=1)
        last_day = calendar.monthrange(today.year, today.month)[1]
        expected_to = today.replace(day=last_day)

        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await get_summary(client, vin=SAMPLE_VIN, period="month")

        called_url = str(route.calls[0].request.url)
        assert f"from={expected_from.isoformat()}" in called_url
        assert f"to={expected_to.isoformat()}" in called_url

    @respx.mock
    @pytest.mark.asyncio
    async def test_period_year(self) -> None:
        today = date.today()
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await get_summary(client, vin=SAMPLE_VIN, period="year")

        called_url = str(route.calls[0].request.url)
        assert f"from={today.year}-01-01" in called_url
        assert f"to={today.year}-12-31" in called_url

    @pytest.mark.asyncio
    async def test_invalid_period_raises(self) -> None:
        client = make_client()
        with pytest.raises(ValueError, match="Invalid period"):
            await get_summary(client, vin=SAMPLE_VIN, period="decade")


# ---------------------------------------------------------------------------
# CLI: trips list
# ---------------------------------------------------------------------------


class TestCLITripsList:
    @respx.mock
    def test_list_success_default_range(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(["list", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        assert "trips" in output["data"]

    @respx.mock
    def test_list_invalid_from_date(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        result = run_trips(
            ["list", "--vin", SAMPLE_VIN, "--from", "not-a-date"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_input"

    @respx.mock
    def test_list_invalid_to_date(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        result = run_trips(
            ["list", "--vin", SAMPLE_VIN, "--to", "bad-date"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_input"

    @respx.mock
    def test_list_api_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(500, text="Server Error")
        )

        result = run_trips(["list", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    def test_list_not_authenticated(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        result = run_trips(["list", "--vin", SAMPLE_VIN], tmp_auth_path, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "not_authenticated"


# ---------------------------------------------------------------------------
# CLI: trips summary
# ---------------------------------------------------------------------------


class TestCLITripsSummary:
    @respx.mock
    def test_summary_default_period(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(["summary", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["period"] == "month"

    @respx.mock
    def test_summary_day_period(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(
            ["summary", "--vin", SAMPLE_VIN, "--period", "day"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["period"] == "day"

    def test_summary_invalid_period(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        result = run_trips(
            ["summary", "--vin", SAMPLE_VIN, "--period", "decade"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_input"

    @respx.mock
    def test_summary_api_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(503, text="Service Unavailable")
        )

        result = run_trips(["summary", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    def test_summary_not_authenticated(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        result = run_trips(["summary", "--vin", SAMPLE_VIN], tmp_auth_path, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "not_authenticated"

    @respx.mock
    def test_summary_week_period(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(
            ["summary", "--vin", SAMPLE_VIN, "--period", "week"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["period"] == "week"

    @respx.mock
    def test_summary_year_period(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(
            ["summary", "--vin", SAMPLE_VIN, "--period", "year"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["period"] == "year"

    @respx.mock
    def test_summary_month_period_explicit(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(
            ["summary", "--vin", SAMPLE_VIN, "--period", "month"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["period"] == "month"


class TestCLITripsSummaryVehicleErrors:
    @respx.mock
    def test_vehicle_not_found_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": "DIFFERENT_VIN_12345"}]})
        )

        result = run_trips(["summary", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "vehicle_not_found"

    @respx.mock
    def test_unknown_error_handled(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            side_effect=RuntimeError("Unexpected")
        )

        result = run_trips(["summary", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"


class TestCLITripsListVehicleErrors:
    @respx.mock
    def test_vehicle_not_found_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": "DIFFERENT_VIN_12345"}]})
        )

        result = run_trips(["list", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "vehicle_not_found"

    @respx.mock
    def test_unknown_error_handled(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            side_effect=RuntimeError("Unexpected")
        )

        result = run_trips(["list", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"

    @respx.mock
    def test_no_vehicles_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": []})
        )

        result = run_trips(["list", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False

    @respx.mock
    def test_list_with_routes_flag(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(
            ["list", "--vin", SAMPLE_VIN, "--route"], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        # Verify route=true was sent
        called_url = str(route.calls[0].request.url)
        assert "route=true" in called_url

    @respx.mock
    def test_list_with_custom_dates(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(
            ["list", "--vin", SAMPLE_VIN, "--from", "2026-01-01", "--to", "2026-01-31"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        called_url = str(route.calls[0].request.url)
        assert "from=2026-01-01" in called_url
        assert "to=2026-01-31" in called_url


def _parse_first_json(text: str) -> dict:
    """Parse the first JSON object from output that may also contain a traceback."""
    obj, _ = json.JSONDecoder().raw_decode(text.strip())
    return obj  # type: ignore[return-value]


class TestCLITripsErrorPaths:
    """Cover the remaining error branches in cli/trips.py."""

    def test_list_token_expired(self, expired_token_file: Path, tmp_config_path: Path) -> None:
        from tyta.core.auth import TokenExpiredError

        with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
            result = run_trips(["list", "--vin", SAMPLE_VIN], expired_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "token_expired"

    def test_summary_token_expired(self, expired_token_file: Path, tmp_config_path: Path) -> None:
        from tyta.core.auth import TokenExpiredError

        with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
            result = run_trips(
                ["summary", "--vin", SAMPLE_VIN], expired_token_file, tmp_config_path
            )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "token_expired"

    def test_list_malformed_token_debug(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        tmp_auth_path.write_text("not-valid-json{")
        from tyta.cli.main import app

        result = runner.invoke(
            app,
            [
                "--debug",
                "-j",
                "--auth-file",
                str(tmp_auth_path),
                "trips",
                "list",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_config"

    def test_summary_malformed_token_debug(
        self, tmp_auth_path: Path, tmp_config_path: Path
    ) -> None:
        tmp_auth_path.write_text("not-valid-json{")
        from tyta.cli.main import app

        result = runner.invoke(
            app,
            [
                "--debug",
                "-j",
                "--auth-file",
                str(tmp_auth_path),
                "trips",
                "summary",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_config"

    @respx.mock
    def test_list_vehicle_api_error_debug(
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
                "trips",
                "list",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    @respx.mock
    def test_summary_vehicle_api_error_debug(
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
                "trips",
                "summary",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    @respx.mock
    def test_list_trips_api_error_debug(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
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
                "trips",
                "list",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    @respx.mock
    def test_list_trips_unknown_error_debug(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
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
                "trips",
                "list",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"

    @respx.mock
    def test_summary_trips_api_error_debug(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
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
                "trips",
                "summary",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    @respx.mock
    def test_summary_unknown_error_debug(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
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
                "trips",
                "summary",
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"

    def test_summary_invalid_period_return(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        """Covers the 'return' line after invalid period check in _trips_summary."""
        result = run_trips(
            ["summary", "--vin", SAMPLE_VIN, "--period", "decade"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_input"

    @respx.mock
    def test_list_no_vehicles_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        """Covers NoVehiclesError branch in _trips_list (line 128)."""
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": []})
        )
        result = run_trips(["list", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False

    @respx.mock
    def test_summary_no_vehicles_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        """Covers NoVehiclesError branch in _trips_summary (line 227)."""
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": []})
        )
        result = run_trips(["summary", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False


TRIP_ID = "00000000-0000-0000-0000-000000000001"

TRIP_DETAIL_PAYLOAD = {
    "payload": {
        "id": TRIP_ID,
        "category": 1,
        "summary": {
            "startLat": 52.0,
            "startLon": 4.0,
            "startTs": "2026-03-01T10:00:00Z",
            "endLat": 52.1,
            "endLon": 4.1,
            "endTs": "2026-03-01T10:30:00Z",
            "length": 15000,
            "duration": 1800,
            "durationIdle": 120,
            "countries": ["NL"],
            "maxSpeed": 120.0,
            "averageSpeed": 80.0,
            "lengthOverspeed": 0,
            "durationOverspeed": 0,
            "lengthHighway": 10000,
            "durationHighway": 900,
            "nightTrip": False,
            "fuelConsumption": None,
        },
        "scores": {
            "global": 85,
            "acceleration": 90,
            "braking": 80,
            "advice": 88,
            "constantSpeed": None,
        },
        "hdc": {
            "evTime": 600,
            "evDistance": 5000,
            "chargeTime": 300,
            "chargeDist": 2000,
            "ecoTime": 900,
            "ecoDist": 7000,
            "powerTime": 200,
            "powerDist": 1500,
        },
        "behaviours": [
            {
                "ts": "2026-03-01T10:05:00Z",
                "type": "A",
                "coachingMsgParams": [{"name": "speed", "unit": "km/h", "value": 95}],
            }
        ],
        "route": [
            {
                "lat": 52.0,
                "lon": 4.0,
                "isEv": True,
                "highway": False,
                "overspeed": False,
                "indexInPoints": 0,
            },
            {
                "lat": 52.05,
                "lon": 4.05,
                "isEv": False,
                "highway": True,
                "overspeed": False,
                "indexInPoints": 1,
            },
            {
                "lat": 52.1,
                "lon": 4.1,
                "isEv": False,
                "highway": True,
                "overspeed": True,
                "indexInPoints": 2,
            },
        ],
    },
    "status": 0,
}


# ---------------------------------------------------------------------------
# Core: get_trip
# ---------------------------------------------------------------------------


class TestGetTrip:
    @respx.mock
    @pytest.mark.asyncio
    async def test_get_trip_calls_correct_endpoint(self) -> None:
        endpoint = f"{API_BASE_URL}/v1/trips/{TRIP_ID}"
        route = respx.get(endpoint).mock(return_value=Response(200, json=TRIP_DETAIL_PAYLOAD))

        client = make_client()
        result = await get_trip(client, vin=SAMPLE_VIN, trip_id=TRIP_ID)

        assert route.called
        assert route.calls[0].request.headers.get("vin") == SAMPLE_VIN
        assert result == TRIP_DETAIL_PAYLOAD

    @respx.mock
    @pytest.mark.asyncio
    async def test_get_trip_api_error_propagates(self) -> None:
        respx.get(f"{API_BASE_URL}/v1/trips/{TRIP_ID}").mock(
            return_value=Response(404, text="Not Found")
        )

        client = make_client()
        with pytest.raises(ToyotaApiError):
            await get_trip(client, vin=SAMPLE_VIN, trip_id=TRIP_ID)


# ---------------------------------------------------------------------------
# Core: list_trips — pagination
# ---------------------------------------------------------------------------


class TestListTripsPagination:
    @respx.mock
    @pytest.mark.asyncio
    async def test_limit_and_page_translate_to_offset(self) -> None:
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        # page=2, limit=5 -> offset=5
        await list_trips(client, vin=SAMPLE_VIN, limit=5, page=2)

        called_url = str(route.calls[0].request.url)
        assert "limit=5" in called_url
        assert "offset=5" in called_url

    @respx.mock
    @pytest.mark.asyncio
    async def test_default_limit_is_10(self) -> None:
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await list_trips(client, vin=SAMPLE_VIN)

        called_url = str(route.calls[0].request.url)
        assert "limit=10" in called_url
        assert "offset=0" in called_url

    @respx.mock
    @pytest.mark.asyncio
    async def test_limit_clamped_to_50(self) -> None:
        route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        client = make_client()
        await list_trips(client, vin=SAMPLE_VIN, limit=100)

        called_url = str(route.calls[0].request.url)
        assert "limit=50" in called_url


# ---------------------------------------------------------------------------
# CLI: trips list — limit/page flags
# ---------------------------------------------------------------------------


class TestCLITripsListPagination:
    @respx.mock
    def test_limit_and_page_flags(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        api_route = respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(
            ["list", "--vin", SAMPLE_VIN, "--limit", "5", "--page", "2"],
            valid_token_file,
            tmp_config_path,
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        # Verify correct limit and offset sent to API
        called_url = str(api_route.calls[0].request.url)
        assert "limit=5" in called_url
        assert "offset=5" in called_url
        # Pagination metadata in envelope
        assert output["data"]["limit"] == 5
        assert output["data"]["page"] == 2

    @respx.mock
    def test_trips_list_includes_id_in_data(
        self, valid_token_file: Path, tmp_config_path: Path
    ) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}{VEHICLE_TRIPS_ENDPOINT}").mock(
            return_value=Response(200, json=TRIPS_PAYLOAD)
        )

        result = run_trips(["list", "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is True
        trips = output["data"]["trips"]["payload"]["trips"]
        assert trips[0]["id"] == TRIP_ID


# ---------------------------------------------------------------------------
# CLI: trips show
# ---------------------------------------------------------------------------


class TestCLITripsShow:
    @respx.mock
    def test_show_success(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}/v1/trips/{TRIP_ID}").mock(
            return_value=Response(200, json=TRIP_DETAIL_PAYLOAD)
        )

        result = run_trips(
            ["show", TRIP_ID, "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is True
        assert output["data"]["trip_id"] == TRIP_ID
        assert "trip" in output["data"]
        # Full waypoint array in envelope
        assert output["data"]["trip"]["payload"]["route"] is not None

    @respx.mock
    def test_show_api_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}/v1/trips/{TRIP_ID}").mock(
            return_value=Response(404, text="Not Found")
        )

        result = run_trips(
            ["show", TRIP_ID, "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    def test_show_not_authenticated(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        result = run_trips(["show", TRIP_ID, "--vin", SAMPLE_VIN], tmp_auth_path, tmp_config_path)
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "not_authenticated"

    @respx.mock
    def test_show_vehicle_not_found(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": "DIFFERENT_VIN_12345"}]})
        )

        result = run_trips(
            ["show", TRIP_ID, "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "vehicle_not_found"

    @respx.mock
    def test_show_unknown_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}/v1/trips/{TRIP_ID}").mock(
            side_effect=RuntimeError("unexpected boom")
        )

        result = run_trips(
            ["show", TRIP_ID, "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"

    def test_show_token_expired(self, expired_token_file: Path, tmp_config_path: Path) -> None:
        from tyta.core.auth import TokenExpiredError

        with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
            result = run_trips(
                ["show", TRIP_ID, "--vin", SAMPLE_VIN], expired_token_file, tmp_config_path
            )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "token_expired"

    def test_show_malformed_token(self, tmp_auth_path: Path, tmp_config_path: Path) -> None:
        tmp_auth_path.write_text("not-valid-json{")
        from tyta.cli.main import app

        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(tmp_auth_path),
                "trips",
                "show",
                TRIP_ID,
                "--vin",
                SAMPLE_VIN,
            ],
            catch_exceptions=False,
        )
        output = _parse_first_json(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_config"

    @respx.mock
    def test_show_vehicle_api_error(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(500, text="Server Error")
        )

        result = run_trips(
            ["show", TRIP_ID, "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is False
        assert output["error"]["code"] == "api_error"

    @respx.mock
    def test_show_no_vehicles(self, valid_token_file: Path, tmp_config_path: Path) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": []})
        )

        result = run_trips(
            ["show", TRIP_ID, "--vin", SAMPLE_VIN], valid_token_file, tmp_config_path
        )
        output = json.loads(result.output)
        assert output["ok"] is False
