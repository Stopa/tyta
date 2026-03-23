# Phase 2: HTTP Client & API Layer — Implementation Plan

## Status
in progress

## Overview
Implements `ToyotaClient` — the stateless HTTP wrapper that handles HMAC header generation,
bearer auth, and all API requests to `API_BASE_URL`. Every subsequent phase calls this client;
no other phase has direct `httpx` usage.

Also provides `ToyotaApiError`, the single exception raised on any non-2xx API response.

## Dependencies
- Phase 1 must be complete ([phase-1-foundation.md](phase-1-foundation.md))

## Acceptance Criteria
All must be true before this phase is marked complete:
- [ ] All quality gates pass (see Step 4 in master.md)
- [ ] `ToyotaClient` sends correct headers on every request (API key, GUID, HMAC, brand, etc.)
- [ ] `ToyotaApiError` raised on non-2xx responses
- [ ] Header generation covers Toyota (`brand="T"`) and Lexus (`brand="L"`) variants
- [ ] `get`, `post`, `put` methods all work; VIN passed via header when provided
- [ ] Tests: HMAC header value, uuid header, brand variants, per-method dispatch, error on non-2xx
- [ ] `pytest --cov=mytoyota --cov-fail-under=80` passes

## Task Breakdown
- [x] Read `../pytoyoda/pytoyoda/api.py` and `const.py` for endpoint paths and constants
- [ ] Create `mytoyota/core/client.py` with `ToyotaClient` and `ToyotaApiError`
- [ ] Create `tests/test_client.py` with full unit test coverage
- [ ] All quality gates pass
- [ ] Open draft PR
- [ ] Convert PR to ready for review

## Progress Notes
2026-03-23 — Phase claimed. Read pytoyoda api.py and const.py to understand endpoint structure.
Key constants confirmed:
  - CLIENT_VERSION = "2.14.0"
  - API_KEY = "tTZipv6liF74PwMfk9Ed68AQ0bISswwf3iHQdqcF"
  - API_BASE_URL = "https://ctpa-oneapi.tceu-ctp-prd.toyotaconnectedeurope.io" (lowercase)
  - HMAC header: hmac_sha256(key=uuid, msg=CLIENT_VERSION) → x-client-ref

Header spec from spec.md:
  - x-api-key, API_KEY, x-guid, guid, x-client-ref (HMAC), x-correlationid (uuid4),
    x-appversion, x-channel, x-brand, x-region, authorization (Bearer), user-agent
  - Lexus adds: x-appbrand="L", brand="L"
  - Vehicle requests add: vin header

## Links
- Master plan: ../master.md
- Spec: ../spec.md
- Workflow: ../workflow.md
- Branch: phase/2-http-client
- PR: (add when opened)
