"""Tests for tyta MCP server — tool registration and happy-path calls."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
import respx
from httpx import Response

from tyta.core.client import API_BASE_URL

# ---------------------------------------------------------------------------
# Shared fixtures / constants
# ---------------------------------------------------------------------------

SAMPLE_VIN = "MCPTEST000000VIN1"
ACCESS_TOKEN = "tok-mcp-test"
UUID = "uuid-mcp-test"

SAMPLE_TOKEN_DATA = {
    "username": "mcp@example.com",
    "access_token": ACCESS_TOKEN,
    "refresh_token": "refresh-mcp-test",
    "uuid": UUID,
    "expires_at": "2099-01-01T00:00:00+00:00",
}


def _patch_token(token_data: dict | None = None) -> object:
    """Return a patch context manager that stubs get_valid_token."""
    data = token_data or SAMPLE_TOKEN_DATA
    return patch("tyta.mcp.tools.get_valid_token", new=AsyncMock(return_value=data))


def _patch_auth_path(tmp_path: Path) -> object:
    """Return a patch context manager that stubs get_auth_path to a tmp path."""
    return patch("tyta.mcp.tools.get_auth_path", return_value=tmp_path / "auth.json")


# ---------------------------------------------------------------------------
# Tool registration
# ---------------------------------------------------------------------------


class TestToolRegistration:
    """Verify all 14 expected tools are registered on the FastMCP instance."""

    def test_all_tools_registered(self) -> None:
        from tyta.mcp.server import mcp

        tool_names = {t.name for t in mcp._tool_manager.list_tools()}
        expected = {
            "auth_status",
            "vehicles_list",
            "telemetry",
            "location",
            "remote_status",
            "health",
            "electric_status",
            "climate_status",
            "trips_list",
            "trips_show",
            "remote_lock",
            "remote_unlock",
            "remote_horn",
            "remote_find",
        }
        assert expected == tool_names

    def test_server_name(self) -> None:
        from tyta.mcp.server import mcp

        assert mcp.name == "tyta"


# ---------------------------------------------------------------------------
# auth_status tool
# ---------------------------------------------------------------------------


class TestAuthStatusTool:
    def test_authenticated(self, tmp_path: Path, valid_token_file: Path) -> None:
        with patch("tyta.mcp.tools.get_auth_path", return_value=valid_token_file):
            from tyta.mcp.tools import tool_auth_status

            result = tool_auth_status()

        assert result["authenticated"] is True
        assert result["username"] == "test@example.com"

    def test_not_authenticated(self, tmp_path: Path) -> None:
        with patch("tyta.mcp.tools.get_auth_path", return_value=tmp_path / "auth.json"):
            from tyta.mcp.tools import tool_auth_status

            result = tool_auth_status()

        assert result["authenticated"] is False


# ---------------------------------------------------------------------------
# vehicles_list tool
# ---------------------------------------------------------------------------


class TestVehiclesListTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(
                200, json={"payload": [{"vin": SAMPLE_VIN, "modelName": "Yaris"}]}
            )
        )

        with _patch_token():
            from tyta.mcp.tools import tool_vehicles_list

            result = await tool_vehicles_list()

        assert isinstance(result, list)
        assert result[0]["vin"] == SAMPLE_VIN


# ---------------------------------------------------------------------------
# telemetry tool
# ---------------------------------------------------------------------------


class TestTelemetryTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        telemetry_payload = {"fuelLevel": 75, "odometer": {"value": 12345}}
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=Response(200, json={"payload": telemetry_payload})
        )

        with _patch_token():
            from tyta.mcp.tools import tool_telemetry

            result = await tool_telemetry(vin=SAMPLE_VIN)

        assert result == telemetry_payload


# ---------------------------------------------------------------------------
# location tool
# ---------------------------------------------------------------------------


class TestLocationTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        location_payload = {"lat": 51.5, "lon": -0.1}
        respx.get(f"{API_BASE_URL}/v1/location").mock(
            return_value=Response(200, json={"payload": location_payload})
        )

        with _patch_token():
            from tyta.mcp.tools import tool_location

            result = await tool_location(vin=SAMPLE_VIN)

        assert result == location_payload


# ---------------------------------------------------------------------------
# remote_status tool
# ---------------------------------------------------------------------------


class TestRemoteStatusTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        status_payload = {"doorLockStatus": "locked", "cautionOverallCount": 0}
        respx.get(f"{API_BASE_URL}/v1/global/remote/status").mock(
            return_value=Response(200, json={"payload": status_payload})
        )

        with _patch_token():
            from tyta.mcp.tools import tool_remote_status

            result = await tool_remote_status(vin=SAMPLE_VIN)

        assert result == status_payload


# ---------------------------------------------------------------------------
# health tool
# ---------------------------------------------------------------------------


class TestHealthTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        health_payload = {"warnings": []}
        respx.get(f"{API_BASE_URL}/v1/vehiclehealth/status").mock(
            return_value=Response(200, json={"payload": health_payload})
        )

        with _patch_token():
            from tyta.mcp.tools import tool_health

            result = await tool_health(vin=SAMPLE_VIN)

        assert result == health_payload


# ---------------------------------------------------------------------------
# electric_status tool
# ---------------------------------------------------------------------------


class TestElectricStatusTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        ev_payload = {"batteryLevel": 80, "chargingStatus": "charging"}
        respx.get(f"{API_BASE_URL}/v1/global/remote/electric/status").mock(
            return_value=Response(200, json={"payload": ev_payload})
        )

        with _patch_token():
            from tyta.mcp.tools import tool_electric_status

            result = await tool_electric_status(vin=SAMPLE_VIN)

        assert result == ev_payload


# ---------------------------------------------------------------------------
# climate_status tool
# ---------------------------------------------------------------------------


class TestClimateStatusTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        climate_payload = {"climateStatus": "on", "temperature": 22.0}
        respx.get(f"{API_BASE_URL}/v1/global/remote/climate-status").mock(
            return_value=Response(200, json={"payload": climate_payload})
        )

        with _patch_token():
            from tyta.mcp.tools import tool_climate_status

            result = await tool_climate_status(vin=SAMPLE_VIN)

        assert result == climate_payload


# ---------------------------------------------------------------------------
# trips_list tool
# ---------------------------------------------------------------------------


class TestTripsListTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        trips_payload = {"payload": [{"tripId": "abc-123", "distance": 10.5}]}
        respx.get(f"{API_BASE_URL}/v1/trips").mock(return_value=Response(200, json=trips_payload))

        with _patch_token():
            from tyta.mcp.tools import tool_trips_list

            result = await tool_trips_list(vin=SAMPLE_VIN)

        assert "payload" in result

    @respx.mock
    @pytest.mark.asyncio
    async def test_with_date_range(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        respx.get(f"{API_BASE_URL}/v1/trips").mock(return_value=Response(200, json={"payload": []}))

        with _patch_token():
            from tyta.mcp.tools import tool_trips_list

            result = await tool_trips_list(
                vin=SAMPLE_VIN, from_date="2024-01-01", to_date="2024-01-31"
            )

        assert "payload" in result


# ---------------------------------------------------------------------------
# trips_show tool
# ---------------------------------------------------------------------------


class TestTripsShowTool:
    @respx.mock
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        trip_id = "trip-uuid-9999"
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        trip_detail = {"payload": {"tripId": trip_id, "distance": 42.0}}
        respx.get(f"{API_BASE_URL}/v1/trips/{trip_id}").mock(
            return_value=Response(200, json=trip_detail)
        )

        with _patch_token():
            from tyta.mcp.tools import tool_trips_show

            result = await tool_trips_show(trip_id=trip_id, vin=SAMPLE_VIN)

        assert result["payload"]["tripId"] == trip_id


# ---------------------------------------------------------------------------
# Write operations — confirm guard
# ---------------------------------------------------------------------------


class TestWriteOperationConfirmGuard:
    """All write ops must refuse when confirm=False."""

    @pytest.mark.asyncio
    async def test_remote_lock_blocked_without_confirm(self) -> None:
        from tyta.mcp.tools import tool_remote_lock

        result = await tool_remote_lock(vin=SAMPLE_VIN, confirm=False)
        assert result["executed"] is False
        assert "confirm" in result["error"]

    @pytest.mark.asyncio
    async def test_remote_unlock_blocked_without_confirm(self) -> None:
        from tyta.mcp.tools import tool_remote_unlock

        result = await tool_remote_unlock(vin=SAMPLE_VIN, confirm=False)
        assert result["executed"] is False

    @pytest.mark.asyncio
    async def test_remote_horn_blocked_without_confirm(self) -> None:
        from tyta.mcp.tools import tool_remote_horn

        result = await tool_remote_horn(vin=SAMPLE_VIN, confirm=False)
        assert result["executed"] is False

    @pytest.mark.asyncio
    async def test_remote_find_blocked_without_confirm(self) -> None:
        from tyta.mcp.tools import tool_remote_find

        result = await tool_remote_find(vin=SAMPLE_VIN, confirm=False)
        assert result["executed"] is False


class TestWriteOperationHappyPath:
    """Write ops execute when confirm=True."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_remote_lock_with_confirm(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        cmd_response = {"status": 0, "message": "Command accepted"}
        respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
            return_value=Response(200, json=cmd_response)
        )

        with _patch_token():
            from tyta.mcp.tools import tool_remote_lock

            result = await tool_remote_lock(vin=SAMPLE_VIN, confirm=True)

        assert result == cmd_response

    @respx.mock
    @pytest.mark.asyncio
    async def test_remote_unlock_with_confirm(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        cmd_response = {"status": 0, "message": "Command accepted"}
        respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
            return_value=Response(200, json=cmd_response)
        )

        with _patch_token():
            from tyta.mcp.tools import tool_remote_unlock

            result = await tool_remote_unlock(vin=SAMPLE_VIN, confirm=True)

        assert result == cmd_response

    @respx.mock
    @pytest.mark.asyncio
    async def test_remote_horn_with_confirm(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        cmd_response = {"status": 0, "message": "Command accepted"}
        respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
            return_value=Response(200, json=cmd_response)
        )

        with _patch_token():
            from tyta.mcp.tools import tool_remote_horn

            result = await tool_remote_horn(vin=SAMPLE_VIN, confirm=True)

        assert result == cmd_response

    @respx.mock
    @pytest.mark.asyncio
    async def test_remote_find_with_confirm(self) -> None:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        cmd_response = {"status": 0, "message": "Command accepted"}
        respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
            return_value=Response(200, json=cmd_response)
        )

        with _patch_token():
            from tyta.mcp.tools import tool_remote_find

            result = await tool_remote_find(vin=SAMPLE_VIN, confirm=True)

        assert result == cmd_response


# ---------------------------------------------------------------------------
# VIN resolution via env var (step 2 of 4-step order)
# ---------------------------------------------------------------------------


class TestVinResolutionEnvVar:
    @respx.mock
    @pytest.mark.asyncio
    async def test_vin_from_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("TOYOTA_VIN", SAMPLE_VIN)
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=Response(200, json={"payload": [{"vin": SAMPLE_VIN}]})
        )
        telemetry_payload = {"fuelLevel": 50}
        respx.get(f"{API_BASE_URL}/v3/telemetry").mock(
            return_value=Response(200, json={"payload": telemetry_payload})
        )

        with _patch_token():
            from tyta.mcp.tools import tool_telemetry

            # No vin passed — should pick up TOYOTA_VIN env var
            result = await tool_telemetry(vin=None)

        assert result == telemetry_payload


# ---------------------------------------------------------------------------
# Module-level check: no imports from tyta.cli
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Auto-auth via env vars
# ---------------------------------------------------------------------------


class TestAutoAuthEnvVars:
    """_get_client() falls back to env-var login when no token file exists."""

    @pytest.mark.asyncio
    async def test_auto_auth_when_no_token_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """When token file is absent but env vars are set, login is called."""
        monkeypatch.setenv("TOYOTA_USERNAME", "envuser@example.com")
        monkeypatch.setenv("TOYOTA_PASSWORD", "envpassword")

        token_data = {**SAMPLE_TOKEN_DATA, "username": "envuser@example.com"}

        with (
            patch("tyta.mcp.tools.get_auth_path", return_value=tmp_path / "auth.json"),
            patch("tyta.mcp.tools.login", new=AsyncMock(return_value=token_data)) as mock_login,
        ):
            from tyta.mcp.tools import _get_client

            client = await _get_client()

        mock_login.assert_called_once_with(
            "envuser@example.com", "envpassword", tmp_path / "auth.json"
        )
        assert client is not None

    @pytest.mark.asyncio
    async def test_raises_runtime_error_when_no_token_and_no_env_vars(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """When token file is absent and env vars are not set, RuntimeError is raised."""
        monkeypatch.delenv("TOYOTA_USERNAME", raising=False)
        monkeypatch.delenv("TOYOTA_PASSWORD", raising=False)

        with patch("tyta.mcp.tools.get_auth_path", return_value=tmp_path / "auth.json"):
            from tyta.mcp.tools import _get_client

            with pytest.raises(RuntimeError, match="Not authenticated"):
                await _get_client()

    @pytest.mark.asyncio
    async def test_raises_runtime_error_when_only_username_set(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Partial env vars (only username) still raise RuntimeError."""
        monkeypatch.setenv("TOYOTA_USERNAME", "envuser@example.com")
        monkeypatch.delenv("TOYOTA_PASSWORD", raising=False)

        with patch("tyta.mcp.tools.get_auth_path", return_value=tmp_path / "auth.json"):
            from tyta.mcp.tools import _get_client

            with pytest.raises(RuntimeError, match="Not authenticated"):
                await _get_client()

    @pytest.mark.asyncio
    async def test_stored_token_used_without_env_vars(self, valid_token_file: Path) -> None:
        """When a valid token file exists, env vars are not needed."""
        with patch("tyta.mcp.tools.get_auth_path", return_value=valid_token_file):
            from tyta.mcp.tools import _get_client

            client = await _get_client()

        assert client is not None


class TestNoCliImports:
    def test_tools_module_has_no_cli_imports(self) -> None:
        import ast
        import importlib.util

        spec = importlib.util.find_spec("tyta.mcp.tools")
        assert spec is not None
        source = Path(spec.origin).read_text()
        tree = ast.parse(source)

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("tyta.cli"), (
                    f"tyta.mcp.tools must not import from tyta.cli, found: {node.module}"
                )

    def test_server_module_has_no_cli_imports(self) -> None:
        import ast
        import importlib.util

        spec = importlib.util.find_spec("tyta.mcp.server")
        assert spec is not None
        source = Path(spec.origin).read_text()
        tree = ast.parse(source)

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("tyta.cli"), (
                    f"tyta.mcp.server must not import from tyta.cli, found: {node.module}"
                )
