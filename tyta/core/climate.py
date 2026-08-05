"""Climate operations: status, settings, on/off."""

from __future__ import annotations

from typing import Any

from tyta.core.client import ToyotaClient

# ---------------------------------------------------------------------------
# Endpoint constants
# ---------------------------------------------------------------------------

VEHICLE_CLIMATE_STATUS_ENDPOINT = "/v1/vehicle/climate-status"
VEHICLE_CLIMATE_SETTINGS_ENDPOINT = "/v1/vehicle/climate-settings"
VEHICLE_CLIMATE_CONTROL_ENDPOINT = "/v2/remote/climate-control"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def get_climate_status(client: ToyotaClient, vin: str) -> dict[str, Any] | None:
    """Fetch the current climate control status.

    Args:
        client: Authenticated ToyotaClient instance.
        vin: Vehicle Identification Number.

    Returns:
        The ``payload`` sub-dict from the climate status API response,
        or ``None`` if the endpoint returned no payload.

    Raises:
        ToyotaApiError: If the API call returns a non-2xx response.

    """
    raw = await client.get(VEHICLE_CLIMATE_STATUS_ENDPOINT, vin=vin)
    return raw.get("payload")


async def get_climate_settings(client: ToyotaClient, vin: str) -> dict[str, Any] | None:
    """Fetch the current climate control settings.

    Args:
        client: Authenticated ToyotaClient instance.
        vin: Vehicle Identification Number.

    Returns:
        The ``payload`` sub-dict from the climate settings API response,
        or ``None`` if the endpoint returned no payload.

    Raises:
        ToyotaApiError: If the API call returns a non-2xx response.

    """
    raw = await client.get(VEHICLE_CLIMATE_SETTINGS_ENDPOINT, vin=vin)
    return raw.get("payload")


async def send_climate_on(client: ToyotaClient, vin: str) -> dict[str, Any]:
    """Send a climate control start command to the vehicle.

    The API rejects a bare start command without a temperature, so the
    vehicle's current saved climate settings are fetched first and their
    temperature is echoed back in the start request.

    Args:
        client: Authenticated ToyotaClient instance.
        vin: Vehicle Identification Number.

    Returns:
        Dict with ``status`` and ``message`` indicating the command was queued.

    Raises:
        ToyotaApiError: If the API call returns a non-2xx response.

    """
    body: dict[str, Any] = {"command": "start"}
    settings = await get_climate_settings(client, vin)
    temperature = (settings or {}).get("temperature")
    if temperature:
        body["temperature"] = temperature
    await client.post(VEHICLE_CLIMATE_CONTROL_ENDPOINT, vin=vin, body=body)
    return {
        "status": "command_queued",
        "message": "Climate on command sent. The vehicle may take a moment to respond.",
    }


async def send_climate_off(client: ToyotaClient, vin: str) -> dict[str, Any]:
    """Send a climate control stop command to the vehicle.

    Args:
        client: Authenticated ToyotaClient instance.
        vin: Vehicle Identification Number.

    Returns:
        Dict with ``status`` and ``message`` indicating the command was queued.

    Raises:
        ToyotaApiError: If the API call returns a non-2xx response.

    """
    body = {"command": "stop"}
    await client.post(VEHICLE_CLIMATE_CONTROL_ENDPOINT, vin=vin, body=body)
    return {
        "status": "command_queued",
        "message": "Climate off command sent. The vehicle may take a moment to respond.",
    }
