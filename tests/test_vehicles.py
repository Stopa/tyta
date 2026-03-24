"""Tests for core/vehicles.py and cli/vehicles.py."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from tyta.core.client import API_BASE_URL, ToyotaClient
from tyta.core.vehicles import (
    NoVehiclesError,
    VehicleNotFoundError,
    get_vehicle,
    list_vehicles,
    resolve_vin,
    set_default_vin,
)

# ---------------------------------------------------------------------------
# Fixtures / constants
# ---------------------------------------------------------------------------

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

SAMPLE_VEHICLE_2 = {
    **SAMPLE_VEHICLE,
    "vin": "VIN0987654321",
    "nickName": "Second Car",
}


@pytest.fixture
def client() -> ToyotaClient:
    return ToyotaClient(access_token="token", uuid="uuid-1234")


@pytest.fixture
def one_vehicle_response() -> dict:
    return {"payload": [SAMPLE_VEHICLE], "status": "OK"}


@pytest.fixture
def two_vehicle_response() -> dict:
    return {"payload": [SAMPLE_VEHICLE, SAMPLE_VEHICLE_2], "status": "OK"}


@pytest.fixture
def empty_vehicle_response() -> dict:
    return {"payload": [], "status": "OK"}


# ---------------------------------------------------------------------------
# list_vehicles — unit tests (async, test core logic directly)
# ---------------------------------------------------------------------------


async def test_list_vehicles_returns_list(client, one_vehicle_response):
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        result = await list_vehicles(client)
    assert len(result) == 1
    assert result[0]["vin"] == "VIN1234567890"


async def test_list_vehicles_filters_nulls(client):
    """Null entries from API must be filtered out."""
    response = {"payload": [None, SAMPLE_VEHICLE, None], "status": "OK"}
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=response)
        )
        result = await list_vehicles(client)
    assert len(result) == 1
    assert result[0]["vin"] == "VIN1234567890"


async def test_list_vehicles_empty(client, empty_vehicle_response):
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=empty_vehicle_response)
        )
        result = await list_vehicles(client)
    assert result == []


async def test_list_vehicles_filters_entries_without_vin(client):
    """Entries missing VIN field are filtered out."""
    response = {"payload": [{"nickName": "no vin car"}], "status": "OK"}
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=response)
        )
        result = await list_vehicles(client)
    assert result == []


# ---------------------------------------------------------------------------
# resolve_vin — all 4 paths (async, test core logic directly)
# ---------------------------------------------------------------------------


async def test_resolve_vin_step1_flag(client, one_vehicle_response):
    """Step 1: --vin flag takes priority over all other sources."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        vin, warnings = await resolve_vin(client, vin_flag="VIN1234567890")
    assert vin == "VIN1234567890"
    assert warnings == []


async def test_resolve_vin_step2_env(client, one_vehicle_response, monkeypatch):
    """Step 2: TOYOTA_VIN env var is used when no flag is set."""
    monkeypatch.setenv("TOYOTA_VIN", "VIN1234567890")
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        vin, warnings = await resolve_vin(client, vin_flag=None)
    assert vin == "VIN1234567890"
    assert warnings == []


async def test_resolve_vin_step3_config(client, one_vehicle_response, tmp_path):
    """Step 3: default_vin from config is used when no flag or env var."""
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({"default_vin": "VIN1234567890"}))
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        vin, warnings = await resolve_vin(client, vin_flag=None, config_path=str(config_file))
    assert vin == "VIN1234567890"
    assert warnings == []


async def test_resolve_vin_step4_auto_select(client, one_vehicle_response, tmp_path):
    """Step 4: auto-select if exactly one vehicle, with a warning."""
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({}))
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        vin, warnings = await resolve_vin(client, vin_flag=None, config_path=str(config_file))
    assert vin == "VIN1234567890"
    assert len(warnings) == 1
    assert "VIN1234567890" in warnings[0]


async def test_resolve_vin_auto_select_warning_contains_vin(client, one_vehicle_response, tmp_path):
    """Auto-select warning message contains the selected VIN."""
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({}))
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        _, warnings = await resolve_vin(client, vin_flag=None, config_path=str(config_file))
    assert any("VIN1234567890" in w for w in warnings)


async def test_resolve_vin_no_vehicles_raises(client, empty_vehicle_response, tmp_path):
    """Raises NoVehiclesError when account has no vehicles."""
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({}))
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=empty_vehicle_response)
        )
        with pytest.raises(NoVehiclesError):
            await resolve_vin(client, vin_flag=None, config_path=str(config_file))


async def test_resolve_vin_multiple_vehicles_no_vin_raises(client, two_vehicle_response, tmp_path):
    """Raises VehicleNotFoundError when multiple vehicles and no VIN specified."""
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({}))
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=two_vehicle_response)
        )
        with pytest.raises(VehicleNotFoundError):
            await resolve_vin(client, vin_flag=None, config_path=str(config_file))


async def test_resolve_vin_flag_not_in_account(client, one_vehicle_response):
    """Raises VehicleNotFoundError when --vin flag specifies unknown VIN."""
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        with pytest.raises(VehicleNotFoundError):
            await resolve_vin(client, vin_flag="UNKNOWN_VIN")


# ---------------------------------------------------------------------------
# set_default_vin (async)
# ---------------------------------------------------------------------------


async def test_set_default_vin_writes_config(client, one_vehicle_response, tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({}))
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        await set_default_vin(client, "VIN1234567890", config_path=str(config_file))
    written = json.loads(config_file.read_text())
    assert written["default_vin"] == "VIN1234567890"


async def test_set_default_vin_invalid_vin_raises(client, one_vehicle_response, tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps({}))
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=one_vehicle_response)
        )
        with pytest.raises(VehicleNotFoundError):
            await set_default_vin(client, "INVALID_VIN", config_path=str(config_file))


# ---------------------------------------------------------------------------
# CLI integration tests (synchronous — CliRunner calls asyncio.run internally)
# ---------------------------------------------------------------------------


def test_cli_vehicles_list_success(valid_token_file):
    """tyta vehicles list returns a valid success envelope."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app, ["-j", "--auth-file", str(valid_token_file), "vehicles", "list"]
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert len(data["data"]["vehicles"]) == 1
    assert data["data"]["vehicles"][0]["vin"] == "VIN1234567890"


def test_cli_vehicles_use_sets_default(valid_token_file, tmp_path):
    """tyta vehicles use <vin> validates and persists VIN to config."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    config_file = tmp_path / "config.json"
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
                "--config-file",
                str(config_file),
                "vehicles",
                "use",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    written = json.loads(config_file.read_text())
    assert written["default_vin"] == "VIN1234567890"


def test_cli_vehicles_use_invalid_vin(valid_token_file):
    """tyta vehicles use with unknown VIN returns vehicle_not_found error."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [SAMPLE_VEHICLE], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "vehicles", "use", "BAD_VIN"],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "vehicle_not_found"


def test_cli_vehicles_list_not_authenticated(tmp_auth_path):
    """tyta vehicles list returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(app, ["-j", "--auth-file", str(tmp_auth_path), "vehicles", "list"])

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_vehicles_list_api_error(valid_token_file):
    """tyta vehicles list returns api_error when API returns non-2xx."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app, ["-j", "--auth-file", str(valid_token_file), "vehicles", "list"]
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_vehicles_use_not_authenticated(tmp_auth_path):
    """tyta vehicles use returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app, ["-j", "--auth-file", str(tmp_auth_path), "vehicles", "use", "VIN1234567890"]
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_vehicles_use_api_error(valid_token_file):
    """tyta vehicles use returns api_error when API returns non-2xx."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "vehicles", "use", "VIN1234567890"],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_vehicles_use_no_vehicles(valid_token_file):
    """tyta vehicles use returns no_vehicles when account has no vehicles."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json={"payload": [], "status": "OK"})
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "vehicles", "use", "VIN1234567890"],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "no_vehicles"


def test_cli_vehicles_list_expired_token(expired_token_file):
    """tyta vehicles list returns token_expired when token is expired and no refresh possible."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    from tyta.cli.main import app
    from tyta.core.auth import TokenExpiredError

    runner = CliRunner()
    with patch("tyta.core.auth.get_valid_token", side_effect=TokenExpiredError()):
        result = runner.invoke(
            app, ["-j", "--auth-file", str(expired_token_file), "vehicles", "list"]
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "token_expired"


# ---------------------------------------------------------------------------
# Fixtures for new subcommands (capabilities / features / subscriptions)
# ---------------------------------------------------------------------------

SAMPLE_VEHICLE_FULL = {
    **SAMPLE_VEHICLE,
    "extendedCapabilities": {
        "climateCapable": True,
        "hornCapable": False,
        "evBattery": True,
    },
    "remoteServiceCapabilities": {
        "dlockUnlockCapable": True,
        "hazardCapable": False,
    },
    "features": {
        "recentTrip": True,
        "drivePulse": True,
        "wifi": False,
    },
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


# ---------------------------------------------------------------------------
# get_vehicle — core unit tests
# ---------------------------------------------------------------------------


async def test_get_vehicle_returns_correct_record(client):
    """get_vehicle returns the matching vehicle dict."""
    response = {"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=response)
        )
        result = await get_vehicle(client, "VIN1234567890")
    assert result["vin"] == "VIN1234567890"
    assert "extendedCapabilities" in result


async def test_get_vehicle_not_found_raises(client):
    """get_vehicle raises VehicleNotFoundError for unknown VIN."""
    response = {"payload": [SAMPLE_VEHICLE], "status": "OK"}
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=response)
        )
        with pytest.raises(VehicleNotFoundError):
            await get_vehicle(client, "UNKNOWN_VIN")


async def test_get_vehicle_no_vehicles_raises(client):
    """get_vehicle raises NoVehiclesError when account has no vehicles."""
    response = {"payload": [], "status": "OK"}
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(200, json=response)
        )
        with pytest.raises(NoVehiclesError):
            await get_vehicle(client, "VIN1234567890")


# ---------------------------------------------------------------------------
# CLI: tyta vehicles capabilities
# ---------------------------------------------------------------------------


def test_cli_vehicles_capabilities_success(valid_token_file):
    """tyta vehicles capabilities returns a valid success envelope with capability data."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(
                200, json={"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
            )
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "vehicles",
                "capabilities",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert "extended_capabilities" in data["data"]
    assert "remote_service_capabilities" in data["data"]


def test_cli_vehicles_capabilities_filters_false_by_default(valid_token_file):
    """tyta vehicles capabilities shows only true flags by default."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(
                200, json={"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
            )
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "vehicles",
                "capabilities",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    ext = data["data"]["extended_capabilities"]
    # hornCapable is False, should be filtered out
    assert "hornCapable" not in ext
    # climateCapable is True, should be present
    assert ext.get("climateCapable") is True


def test_cli_vehicles_capabilities_all_flag(valid_token_file):
    """tyta vehicles capabilities --all shows all flags including false."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(
                200, json={"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
            )
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "vehicles",
                "capabilities",
                "--vin",
                "VIN1234567890",
                "--all",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    ext = data["data"]["extended_capabilities"]
    # hornCapable is False, should be present when --all is used
    assert "hornCapable" in ext
    assert ext["hornCapable"] is False


def test_cli_vehicles_capabilities_not_authenticated(tmp_auth_path):
    """tyta vehicles capabilities returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "vehicles", "capabilities"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


# ---------------------------------------------------------------------------
# CLI: tyta vehicles features
# ---------------------------------------------------------------------------


def test_cli_vehicles_features_success(valid_token_file):
    """tyta vehicles features returns a valid success envelope with features data."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(
                200, json={"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
            )
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "vehicles",
                "features",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert "features" in data["data"]


def test_cli_vehicles_features_filters_false_by_default(valid_token_file):
    """tyta vehicles features shows only true flags by default."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(
                200, json={"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
            )
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "vehicles",
                "features",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    features = data["data"]["features"]
    # wifi is False, should be filtered out
    assert "wifi" not in features
    # recentTrip is True, should be present
    assert features.get("recentTrip") is True


def test_cli_vehicles_features_all_flag(valid_token_file):
    """tyta vehicles features --all shows all flags including false."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(
                200, json={"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
            )
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "vehicles",
                "features",
                "--vin",
                "VIN1234567890",
                "--all",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    features = data["data"]["features"]
    # wifi is False, should appear when --all is used
    assert "wifi" in features
    assert features["wifi"] is False


def test_cli_vehicles_features_not_authenticated(tmp_auth_path):
    """tyta vehicles features returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "vehicles", "features"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_vehicles_capabilities_api_error(valid_token_file):
    """tyta vehicles capabilities returns api_error when API returns non-2xx."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "vehicles", "capabilities"],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


def test_cli_vehicles_features_api_error(valid_token_file):
    """tyta vehicles features returns api_error when API returns non-2xx."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "vehicles", "features"],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"


# ---------------------------------------------------------------------------
# CLI: tyta vehicles subscriptions
# ---------------------------------------------------------------------------


def test_cli_vehicles_subscriptions_success(valid_token_file):
    """tyta vehicles subscriptions returns a valid success envelope with subscription data."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(
                200, json={"payload": [SAMPLE_VEHICLE_FULL], "status": "OK"}
            )
        )
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(valid_token_file),
                "vehicles",
                "subscriptions",
                "--vin",
                "VIN1234567890",
            ],
        )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["ok"] is True
    assert data["data"]["vin"] == "VIN1234567890"
    assert "subscriptions" in data["data"]
    assert len(data["data"]["subscriptions"]) == 1
    assert data["data"]["subscriptions"][0]["productName"] == "Safety Connect"


def test_cli_vehicles_subscriptions_not_authenticated(tmp_auth_path):
    """tyta vehicles subscriptions returns not_authenticated when no token file."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["-j", "--auth-file", str(tmp_auth_path), "vehicles", "subscriptions"],
    )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "not_authenticated"


def test_cli_vehicles_subscriptions_api_error(valid_token_file):
    """tyta vehicles subscriptions returns api_error when API returns non-2xx."""
    from typer.testing import CliRunner

    from tyta.cli.main import app

    runner = CliRunner()
    with respx.mock:
        respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        result = runner.invoke(
            app,
            ["-j", "--auth-file", str(valid_token_file), "vehicles", "subscriptions"],
        )

    assert result.exit_code == 1, result.output
    data = json.loads(result.output)
    assert data["ok"] is False
    assert data["error"]["code"] == "api_error"
