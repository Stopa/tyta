"""Trip history and summary operations."""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any

from mytoyota.core.client import ToyotaClient

# ---------------------------------------------------------------------------
# Endpoint constants
# ---------------------------------------------------------------------------

VEHICLE_TRIPS_ENDPOINT = "/v1/trips"

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def list_trips(
    client: ToyotaClient,
    vin: str,
    from_date: date | None = None,
    to_date: date | None = None,
    route: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Fetch trip history for a vehicle.

    Args:
        client: Authenticated ToyotaClient instance.
        vin: Vehicle Identification Number.
        from_date: Start date (inclusive). Defaults to today minus 30 days.
        to_date: End date (inclusive). Defaults to today.
        route: If True, include per-trip route geometry.
        limit: Maximum trips to return (max 50).
        offset: Pagination offset.

    Returns:
        Raw trips response dict from the API.

    Raises:
        ToyotaApiError: If the API returns a non-2xx response.

    """
    today = date.today()
    if to_date is None:
        to_date = today
    if from_date is None:
        from_date = today - timedelta(days=30)

    params: dict[str, Any] = {
        "from": from_date.isoformat(),
        "to": to_date.isoformat(),
        "route": str(route).lower(),
        "summary": "false",
        "limit": limit,
        "offset": offset,
    }
    return await client.get(VEHICLE_TRIPS_ENDPOINT, vin=vin, params=params)


async def get_summary(
    client: ToyotaClient,
    vin: str,
    period: str = "month",
) -> dict[str, Any]:
    """Fetch trip summary for a vehicle for the given period.

    Computes the date range for the period and queries the trips endpoint
    with summary=true.

    Args:
        client: Authenticated ToyotaClient instance.
        vin: Vehicle Identification Number.
        period: One of "day", "week", "month", "year". Defaults to "month".

    Returns:
        Raw trips response dict (with summary payload) from the API.

    Raises:
        ToyotaApiError: If the API returns a non-2xx response.
        ValueError: If period is not one of the supported values.

    """
    today = date.today()

    if period == "day":
        from_date = today
        to_date = today
    elif period == "week":
        # Monday=0, Sunday=6
        days_since_monday = today.weekday()
        from_date = today - timedelta(days=days_since_monday)
        to_date = from_date + timedelta(days=6)
    elif period == "month":
        from_date = today.replace(day=1)
        last_day = calendar.monthrange(today.year, today.month)[1]
        to_date = today.replace(day=last_day)
    elif period == "year":
        from_date = date(today.year, 1, 1)
        to_date = date(today.year, 12, 31)
    else:
        raise ValueError(f"Invalid period '{period}'. Must be one of: day, week, month, year.")

    params: dict[str, Any] = {
        "from": from_date.isoformat(),
        "to": to_date.isoformat(),
        "route": "false",
        "summary": "true",
        "limit": 50,
        "offset": 0,
    }
    return await client.get(VEHICLE_TRIPS_ENDPOINT, vin=vin, params=params)
