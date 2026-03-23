"""Shared test fixtures."""

from __future__ import annotations

import json
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FUTURE_EXPIRES_AT = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
PAST_EXPIRES_AT = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()

SAMPLE_TOKEN_DATA = {
    "username": "test@example.com",
    "access_token": "access_token_value",
    "refresh_token": "refresh_token_value",
    "uuid": "test-uuid-1234",
    "expires_at": FUTURE_EXPIRES_AT,
}

SAMPLE_EXPIRED_TOKEN_DATA = {
    **SAMPLE_TOKEN_DATA,
    "expires_at": PAST_EXPIRES_AT,
}


@pytest.fixture
def tmp_auth_path(tmp_path: Path) -> Path:
    """Return a tmp path for auth token file."""
    return tmp_path / "auth.json"


@pytest.fixture
def tmp_config_path(tmp_path: Path) -> Path:
    """Return a tmp path for config file."""
    return tmp_path / "config.json"


@pytest.fixture
def valid_token_file(tmp_auth_path: Path) -> Path:
    """Write a valid (non-expired) token file and return its path."""
    tmp_auth_path.write_text(json.dumps(SAMPLE_TOKEN_DATA, indent=2))
    os.chmod(tmp_auth_path, stat.S_IRUSR | stat.S_IWUSR)
    return tmp_auth_path


@pytest.fixture
def expired_token_file(tmp_auth_path: Path) -> Path:
    """Write an expired token file and return its path."""
    tmp_auth_path.write_text(json.dumps(SAMPLE_EXPIRED_TOKEN_DATA, indent=2))
    os.chmod(tmp_auth_path, stat.S_IRUSR | stat.S_IWUSR)
    return tmp_auth_path
