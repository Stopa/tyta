"""Vehicle status: telemetry, location, remote/lock status, health."""

from __future__ import annotations

from typing import Any

from mytoyota.core.client import ToyotaClient

# ---------------------------------------------------------------------------
# Endpoint constants
# ---------------------------------------------------------------------------

VEHICLE_LOCATION_ENDPOINT = "/v1/location"
VEHICLE_HEALTH_STATUS_ENDPOINT = "/v1/vehiclehealth/status"
VEHICLE_GLOBAL_REMOTE_STATUS_ENDPOINT = "/v1/global/remote/status"
VEHICLE_TELEMETRY_ENDPOINT = "/v3/telemetry"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def get_status(client: ToyotaClient, vin: str) -> dict[str, Any]:
    """Fetch and merge all status data for a vehicle.

    Calls telemetry, location, remote status, and vehicle health endpoints
    concurrently and combines the results into a single dict.

    Args:
        client: Authenticated ToyotaClient instance.
        vin: Vehicle Identification Number.

    Returns:
        Dict containing keys: telemetry, location, remote_status, health.
        Each value is the ``payload`` sub-dict from the respective API
        response, or ``None`` if the endpoint returned no payload.

    Raises:
        ToyotaApiError: If any API call returns a non-2xx response.

    """
    import asyncio

    telemetry_task = asyncio.create_task(client.get(VEHICLE_TELEMETRY_ENDPOINT, vin=vin))
    location_task = asyncio.create_task(client.get(VEHICLE_LOCATION_ENDPOINT, vin=vin))
    remote_status_task = asyncio.create_task(
        client.get(VEHICLE_GLOBAL_REMOTE_STATUS_ENDPOINT, vin=vin)
    )
    health_task = asyncio.create_task(client.get(VEHICLE_HEALTH_STATUS_ENDPOINT, vin=vin))

    telemetry_raw, location_raw, remote_status_raw, health_raw = await asyncio.gather(
        telemetry_task,
        location_task,
        remote_status_task,
        health_task,
    )

    return {
        "telemetry": telemetry_raw.get("payload"),
        "location": location_raw.get("payload"),
        "remote_status": remote_status_raw.get("payload"),
        "health": health_raw.get("payload"),
    }
