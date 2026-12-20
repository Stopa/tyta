"""Tests for ToyotaClient (core/client.py)."""

from __future__ import annotations

import hashlib
import hmac
import json

import pytest
import respx
from httpx import Response

from tyta.core.client import (
    API_BASE_URL,
    API_KEY,
    CLIENT_OSNAME,
    CLIENT_VERSION,
    ToyotaApiError,
    ToyotaClient,
    _hmac_sha256,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ACCESS_TOKEN = "test-access-token"
UUID = "test-uuid-5678"
SAMPLE_VIN = "JTMHV05J304012345"


def make_client(brand: str = "T") -> ToyotaClient:
    return ToyotaClient(access_token=ACCESS_TOKEN, uuid=UUID, brand=brand)


def expected_hmac(uuid: str = UUID) -> str:
    return hmac.new(CLIENT_VERSION.encode(), uuid.encode(), hashlib.sha256).hexdigest()


# ---------------------------------------------------------------------------
# Unit tests for _hmac_sha256 helper
# ---------------------------------------------------------------------------


def test_hmac_sha256_returns_hex_string() -> None:
    result = _hmac_sha256("mykey", "mymessage")
    assert isinstance(result, str)
    assert len(result) == 64  # SHA-256 produces 32 bytes → 64 hex chars


def test_hmac_sha256_is_deterministic() -> None:
    assert _hmac_sha256("key", "msg") == _hmac_sha256("key", "msg")


def test_hmac_sha256_differs_with_different_key() -> None:
    assert _hmac_sha256("key1", "msg") != _hmac_sha256("key2", "msg")


def test_hmac_sha256_differs_with_different_message() -> None:
    assert _hmac_sha256("key", "msg1") != _hmac_sha256("key", "msg2")


def test_hmac_sha256_matches_stdlib() -> None:
    key, msg = "test-uuid", CLIENT_VERSION
    expected = hmac.new(key.encode(), msg.encode(), hashlib.sha256).hexdigest()
    assert _hmac_sha256(key, msg) == expected


# ---------------------------------------------------------------------------
# Header generation
# ---------------------------------------------------------------------------


def test_prepare_headers_toyota_brand() -> None:
    client = make_client(brand="T")
    headers = client._prepare_headers()

    assert headers["x-api-key"] == API_KEY
    assert headers["API_KEY"] == API_KEY
    assert headers["x-guid"] == UUID
    assert headers["guid"] == UUID
    assert headers["x-client-ref"] == expected_hmac()
    assert headers["x-appversion"] == CLIENT_VERSION
    assert headers["x-osname"] == CLIENT_OSNAME
    assert headers["x-channel"] == "ONEAPP"
    assert headers["x-brand"] == "T"
    assert headers["x-region"] == "EU"
    assert headers["authorization"] == f"Bearer {ACCESS_TOKEN}"
    assert headers["user-agent"] == "okhttp/4.10.0"

    # Toyota brand must NOT have Lexus-specific headers
    assert "x-appbrand" not in headers
    assert "brand" not in headers


def test_prepare_headers_lexus_brand() -> None:
    client = make_client(brand="L")
    headers = client._prepare_headers()

    assert headers["x-brand"] == "L"
    assert headers["x-appbrand"] == "L"
    assert headers["brand"] == "L"


def test_prepare_headers_includes_vin_when_provided() -> None:
    client = make_client()
    headers = client._prepare_headers(vin=SAMPLE_VIN)
    assert headers["vin"] == SAMPLE_VIN


def test_prepare_headers_no_vin_when_not_provided() -> None:
    client = make_client()
    headers = client._prepare_headers()
    assert "vin" not in headers


def test_prepare_headers_x_correlationid_is_unique() -> None:
    client = make_client()
    h1 = client._prepare_headers()
    h2 = client._prepare_headers()
    # Each call should produce a fresh UUID
    assert h1["x-correlationid"] != h2["x-correlationid"]


def test_prepare_headers_hmac_uses_uuid_as_key() -> None:
    client = ToyotaClient(access_token="tok", uuid="unique-uuid")
    headers = client._prepare_headers()
    assert headers["x-client-ref"] == _hmac_sha256(CLIENT_VERSION, "unique-uuid")


# ---------------------------------------------------------------------------
# GET method
# ---------------------------------------------------------------------------


@respx.mock
async def test_get_success() -> None:
    payload = {"key": "value"}
    respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(return_value=Response(200, json=payload))

    client = make_client()
    result = await client.get("/v2/vehicle/guid")
    assert result == payload


@respx.mock
async def test_get_sends_correct_headers() -> None:
    route = respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(return_value=Response(200, json={}))

    client = make_client()
    await client.get("/v2/vehicle/guid")

    request = route.calls.last.request
    assert request.headers["x-api-key"] == API_KEY
    assert request.headers["authorization"] == f"Bearer {ACCESS_TOKEN}"
    assert request.headers["x-guid"] == UUID


@respx.mock
async def test_get_with_vin_header() -> None:
    route = respx.get(f"{API_BASE_URL}/v1/location").mock(return_value=Response(200, json={}))

    client = make_client()
    await client.get("/v1/location", vin=SAMPLE_VIN)

    request = route.calls.last.request
    assert request.headers["vin"] == SAMPLE_VIN


@respx.mock
async def test_get_with_params() -> None:
    route = respx.get(f"{API_BASE_URL}/v1/trips").mock(return_value=Response(200, json={}))

    client = make_client()
    await client.get("/v1/trips", params={"from": "2026-01-01", "to": "2026-01-31"})

    request = route.calls.last.request
    assert "from=2026-01-01" in str(request.url)
    assert "to=2026-01-31" in str(request.url)


@respx.mock
async def test_get_raises_toyota_api_error_on_4xx() -> None:
    respx.get(f"{API_BASE_URL}/v1/location").mock(return_value=Response(404, text="Not Found"))

    client = make_client()
    with pytest.raises(ToyotaApiError) as exc_info:
        await client.get("/v1/location")

    assert exc_info.value.status_code == 404
    assert "Not Found" in exc_info.value.message


@respx.mock
async def test_get_raises_toyota_api_error_on_5xx() -> None:
    respx.get(f"{API_BASE_URL}/v1/location").mock(
        return_value=Response(500, text="Internal Server Error")
    )

    client = make_client()
    with pytest.raises(ToyotaApiError) as exc_info:
        await client.get("/v1/location")

    assert exc_info.value.status_code == 500


# ---------------------------------------------------------------------------
# POST method
# ---------------------------------------------------------------------------


@respx.mock
async def test_post_success() -> None:
    payload = {"status": "ok"}
    respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
        return_value=Response(200, json=payload)
    )

    client = make_client()
    result = await client.post("/v1/global/remote/command", body={"command": "lock"})
    assert result == payload


@respx.mock
async def test_post_sends_json_body() -> None:
    route = respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
        return_value=Response(200, json={})
    )

    client = make_client()
    await client.post("/v1/global/remote/command", body={"beepCount": 3, "command": "horn"})

    request = route.calls.last.request
    body = json.loads(request.content)
    assert body == {"beepCount": 3, "command": "horn"}


@respx.mock
async def test_post_with_vin() -> None:
    route = respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
        return_value=Response(200, json={})
    )

    client = make_client()
    await client.post("/v1/global/remote/command", vin=SAMPLE_VIN)

    request = route.calls.last.request
    assert request.headers["vin"] == SAMPLE_VIN


@respx.mock
async def test_post_raises_toyota_api_error_on_non_2xx() -> None:
    respx.post(f"{API_BASE_URL}/v1/global/remote/command").mock(
        return_value=Response(401, text="Unauthorized")
    )

    client = make_client()
    with pytest.raises(ToyotaApiError) as exc_info:
        await client.post("/v1/global/remote/command")

    assert exc_info.value.status_code == 401


@respx.mock
async def test_post_no_body() -> None:
    route = respx.post(f"{API_BASE_URL}/v1/global/remote/electric/realtime-status").mock(
        return_value=Response(200, json={"status": 0})
    )

    client = make_client()
    result = await client.post("/v1/global/remote/electric/realtime-status", vin=SAMPLE_VIN)
    assert result == {"status": 0}

    request = route.calls.last.request
    assert request.headers["vin"] == SAMPLE_VIN


# ---------------------------------------------------------------------------
# PUT method
# ---------------------------------------------------------------------------


@respx.mock
async def test_put_success() -> None:
    payload = {"status": 0}
    respx.put(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
        return_value=Response(200, json=payload)
    )

    client = make_client()
    result = await client.put(
        "/v1/vehicle/climate-settings",
        vin=SAMPLE_VIN,
        body={"temperature": 22.0},
    )
    assert result == payload


@respx.mock
async def test_put_sends_json_body() -> None:
    route = respx.put(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
        return_value=Response(200, json={})
    )

    client = make_client()
    await client.put(
        "/v1/vehicle/climate-settings",
        body={"temperature": 21.5, "unit": "C"},
    )

    request = route.calls.last.request
    body = json.loads(request.content)
    assert body == {"temperature": 21.5, "unit": "C"}


@respx.mock
async def test_put_raises_toyota_api_error_on_non_2xx() -> None:
    respx.put(f"{API_BASE_URL}/v1/vehicle/climate-settings").mock(
        return_value=Response(403, text="Forbidden")
    )

    client = make_client()
    with pytest.raises(ToyotaApiError) as exc_info:
        await client.put("/v1/vehicle/climate-settings")

    assert exc_info.value.status_code == 403
    assert "Forbidden" in exc_info.value.message


# ---------------------------------------------------------------------------
# ToyotaApiError
# ---------------------------------------------------------------------------


def test_toyota_api_error_attributes() -> None:
    err = ToyotaApiError(429, "Rate limited")
    assert err.status_code == 429
    assert err.message == "Rate limited"
    assert "429" in str(err)
    assert "Rate limited" in str(err)


# ---------------------------------------------------------------------------
# Lexus brand headers in actual requests
# ---------------------------------------------------------------------------


@respx.mock
async def test_lexus_brand_headers_sent_in_request() -> None:
    route = respx.get(f"{API_BASE_URL}/v2/vehicle/guid").mock(return_value=Response(200, json={}))

    client = ToyotaClient(access_token=ACCESS_TOKEN, uuid=UUID, brand="L")
    await client.get("/v2/vehicle/guid")

    request = route.calls.last.request
    assert request.headers["x-brand"] == "L"
    assert request.headers["x-appbrand"] == "L"
    assert request.headers["brand"] == "L"
