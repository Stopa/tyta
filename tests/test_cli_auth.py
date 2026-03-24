"""Tests for tyta.cli.auth and tyta.cli.main."""

from __future__ import annotations

import json
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from typer.testing import CliRunner

from tyta.cli.main import app
from tyta.core.auth import (
    InvalidUsernameError,
    LoginError,
)

runner = CliRunner()

FAKE_ID_TOKEN = (
    "eyJhbGciOiAiUlMyNTYiLCAidHlwIjogIkpXVCJ9"
    ".eyJ1dWlkIjogInRlc3QtdXVpZC1mcm9tLWp3dCIsICJzdWIiOiAidGVzdEBleGFtcGxlLmNvbSJ9"
    ".ZmFrZXNpZ25hdHVyZQ"
)

TOKEN_RESPONSE = {
    "access_token": "new_access_token",
    "refresh_token": "new_refresh_token",
    "id_token": FAKE_ID_TOKEN,
    "expires_in": 3600,
}


def make_token_data(expired: bool = False) -> dict:
    if expired:
        expires = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    else:
        expires = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    return {
        "username": "test@example.com",
        "access_token": "test_access_token",
        "refresh_token": "test_refresh_token",
        "uuid": "test-uuid",
        "expires_at": expires,
    }


class TestAuthStatusCommand:
    def test_status_unauthenticated(self, tmp_path: Path) -> None:
        auth_file = tmp_path / "auth.json"
        result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "status"])
        assert result.exit_code == 0
        output = json.loads(result.stdout)
        assert output["ok"] is True
        assert output["data"]["authenticated"] is False
        assert output["data"]["username"] is None

    def test_status_authenticated(self, tmp_path: Path) -> None:
        auth_file = tmp_path / "auth.json"
        auth_file.write_text(json.dumps(make_token_data()))
        result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "status"])
        assert result.exit_code == 0
        output = json.loads(result.stdout)
        assert output["ok"] is True
        assert output["data"]["authenticated"] is True
        assert output["data"]["username"] == "test@example.com"
        assert output["data"]["expired"] is False

    def test_status_expired_token(self, tmp_path: Path) -> None:
        auth_file = tmp_path / "auth.json"
        auth_file.write_text(json.dumps(make_token_data(expired=True)))
        result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "status"])
        assert result.exit_code == 0
        output = json.loads(result.stdout)
        assert output["ok"] is True
        assert output["data"]["expired"] is True


class TestAuthLogoutCommand:
    def test_logout_when_logged_in(self, tmp_path: Path) -> None:
        auth_file = tmp_path / "auth.json"
        auth_file.write_text(json.dumps(make_token_data()))
        result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "logout"])
        assert result.exit_code == 0
        output = json.loads(result.stdout)
        assert output["ok"] is True
        assert not auth_file.exists()

    def test_logout_when_not_logged_in(self, tmp_path: Path) -> None:
        auth_file = tmp_path / "auth.json"
        result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "logout"])
        assert result.exit_code == 0
        output = json.loads(result.stdout)
        assert output["ok"] is True


class TestAuthLoginCommand:
    def test_login_with_env_vars(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("TOYOTA_USERNAME", "user@example.com")
        monkeypatch.setenv("TOYOTA_PASSWORD", "secret")
        auth_file = tmp_path / "auth.json"

        with patch(
            "tyta.core.auth._full_auth_flow",
            new=AsyncMock(
                return_value={
                    "username": "user@example.com",
                    "access_token": "tok",
                    "refresh_token": "rtok",
                    "uuid": "uuid-abc",
                    "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                }
            ),
        ):
            result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "login"])

        assert result.exit_code == 0
        output = json.loads(result.stdout)
        assert output["ok"] is True
        assert output["data"]["username"] == "user@example.com"
        # Token file should be created with 600 perms
        assert auth_file.exists()
        perms = oct(stat.S_IMODE(os.stat(auth_file).st_mode))
        assert perms == "0o600"

    def test_login_invalid_username_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("TOYOTA_USERNAME", "bad@example.com")
        monkeypatch.setenv("TOYOTA_PASSWORD", "secret")
        auth_file = tmp_path / "auth.json"

        with patch(
            "tyta.core.auth._full_auth_flow",
            new=AsyncMock(side_effect=InvalidUsernameError()),
        ):
            result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "login"])

        assert result.exit_code == 1
        output = json.loads(result.stdout)
        assert output["ok"] is False
        assert output["error"]["code"] == "invalid_input"

    def test_login_auth_error(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("TOYOTA_USERNAME", "u@example.com")
        monkeypatch.setenv("TOYOTA_PASSWORD", "pass")
        auth_file = tmp_path / "auth.json"

        with patch(
            "tyta.core.auth._full_auth_flow",
            new=AsyncMock(side_effect=LoginError("Auth failed")),
        ):
            result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "login"])

        assert result.exit_code == 1
        output = json.loads(result.stdout)
        assert output["ok"] is False

    def test_login_unknown_error(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("TOYOTA_USERNAME", "u@example.com")
        monkeypatch.setenv("TOYOTA_PASSWORD", "pass")
        auth_file = tmp_path / "auth.json"

        with patch(
            "tyta.core.auth._full_auth_flow",
            new=AsyncMock(side_effect=RuntimeError("Unexpected error")),
        ):
            result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "login"])

        assert result.exit_code == 1
        output = json.loads(result.stdout)
        assert output["ok"] is False
        assert output["error"]["code"] == "unknown_error"


class TestGlobalOptions:
    def test_debug_flag_accepted(self, tmp_path: Path) -> None:
        auth_file = tmp_path / "auth.json"
        result = runner.invoke(
            app, ["-j", "--debug", "--auth-file", str(auth_file), "auth", "status"]
        )
        assert result.exit_code == 0

    def test_config_file_flag_accepted(self, tmp_path: Path) -> None:
        auth_file = tmp_path / "auth.json"
        config_file = tmp_path / "config.json"
        result = runner.invoke(
            app,
            [
                "-j",
                "--auth-file",
                str(auth_file),
                "--config-file",
                str(config_file),
                "auth",
                "status",
            ],
        )
        assert result.exit_code == 0

    def test_json_flag_produces_valid_json(self, tmp_path: Path) -> None:
        """--json / -j flag produces parseable JSON envelope on stdout."""
        auth_file = tmp_path / "auth.json"
        result = runner.invoke(app, ["-j", "--auth-file", str(auth_file), "auth", "status"])
        parsed = json.loads(result.stdout)
        assert "ok" in parsed

    def test_human_mode_produces_non_json_output(self, tmp_path: Path) -> None:
        """Default human mode produces rich text (not JSON) on stdout."""
        auth_file = tmp_path / "auth.json"
        result = runner.invoke(app, ["--auth-file", str(auth_file), "auth", "status"])
        assert result.exit_code == 0
        # stdout should not be a JSON object
        assert not result.stdout.strip().startswith("{")
