"""Tests for tyta.core.auth."""

from __future__ import annotations

import json
import os
import stat
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
import respx

from tyta.core.auth import (
    ACCESS_TOKEN_URL,
    AUTHENTICATE_URL,
    AUTHORIZE_URL,
    InvalidUsernameError,
    LoginError,
    NotAuthenticatedError,
    TokenExpiredError,
    _parse_token_response,
    _perform_authentication,
    _perform_authorization,
    _refresh_tokens,
    _retrieve_tokens,
    get_auth_path,
    get_valid_token,
    load_token_file,
    login,
    logout,
    save_token_file,
    status,
)

# Minimal fake JWT with uuid claim (no real signature — verify_signature=False)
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


class TestGetAuthPath:
    def test_returns_default_when_no_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("TOYOTA_AUTH_FILE", raising=False)
        path = get_auth_path()
        assert path == Path.home() / ".config" / "tyta-cli" / "auth.json"

    def test_uses_env_var(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("TOYOTA_AUTH_FILE", str(tmp_path / "custom_auth.json"))
        path = get_auth_path()
        assert path == tmp_path / "custom_auth.json"

    def test_override_wins_over_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("TOYOTA_AUTH_FILE", str(tmp_path / "env_auth.json"))
        path = get_auth_path(override=str(tmp_path / "override_auth.json"))
        assert path == tmp_path / "override_auth.json"

    def test_override_wins_over_default(self, tmp_path: Path) -> None:
        path = get_auth_path(override=str(tmp_path / "my_auth.json"))
        assert path == tmp_path / "my_auth.json"


class TestTokenFileIO:
    def test_save_creates_file_with_600_perms(self, tmp_auth_path: Path) -> None:
        data = {"access_token": "abc"}
        save_token_file(data, tmp_auth_path)
        assert tmp_auth_path.exists()
        perms = oct(stat.S_IMODE(os.stat(tmp_auth_path).st_mode))
        assert perms == "0o600"

    def test_save_overwrites_and_resets_perms(self, tmp_auth_path: Path) -> None:
        # Write with wider perms first
        save_token_file({"v": 1}, tmp_auth_path)
        os.chmod(tmp_auth_path, 0o644)
        # Overwrite — should reset perms
        save_token_file({"v": 2}, tmp_auth_path)
        perms = oct(stat.S_IMODE(os.stat(tmp_auth_path).st_mode))
        assert perms == "0o600"

    def test_load_returns_data(self, valid_token_file: Path) -> None:
        data = load_token_file(valid_token_file)
        assert data["username"] == "test@example.com"

    def test_load_raises_not_authenticated_when_missing(self, tmp_auth_path: Path) -> None:
        with pytest.raises(NotAuthenticatedError):
            load_token_file(tmp_auth_path)

    def test_load_raises_json_error_on_bad_file(self, tmp_auth_path: Path) -> None:
        tmp_auth_path.write_text("not valid json")
        with pytest.raises(json.JSONDecodeError):
            load_token_file(tmp_auth_path)

    def test_save_creates_parent_dirs(self, tmp_path: Path) -> None:
        deep_path = tmp_path / "a" / "b" / "c" / "auth.json"
        save_token_file({"k": "v"}, deep_path)
        assert deep_path.exists()


class TestParseTokenResponse:
    def test_parses_all_fields(self) -> None:
        result = _parse_token_response(TOKEN_RESPONSE, "user@example.com")
        assert result["username"] == "user@example.com"
        assert result["access_token"] == "new_access_token"
        assert result["refresh_token"] == "new_refresh_token"
        assert result["uuid"] == "test-uuid-from-jwt"
        assert "expires_at" in result

    def test_raises_login_error_on_missing_fields(self) -> None:
        with pytest.raises(LoginError):
            _parse_token_response({"access_token": "x"}, "u@u.com")

    def test_expires_at_is_in_future(self) -> None:
        result = _parse_token_response(TOKEN_RESPONSE, "user@example.com")
        expires_at = datetime.fromisoformat(result["expires_at"])
        assert expires_at > datetime.now(timezone.utc)


class TestPerformAuthentication:
    @respx.mock
    async def test_returns_token_id_on_success(self) -> None:
        # First call returns callbacks
        respx.post(AUTHENTICATE_URL).mock(
            side_effect=[
                httpx.Response(
                    200,
                    json={
                        "callbacks": [
                            {
                                "type": "NameCallback",
                                "output": [{"value": "User Name"}],
                                "input": [{"value": ""}],
                            },
                            {
                                "type": "PasswordCallback",
                                "output": [{"value": ""}],
                                "input": [{"value": ""}],
                            },
                        ]
                    },
                ),
                httpx.Response(200, json={"tokenId": "my-token-id"}),
            ]
        )
        async with httpx.AsyncClient() as client:
            token_id = await _perform_authentication(client, "user@x.com", "pass")
        assert token_id == "my-token-id"

    @respx.mock
    async def test_raises_invalid_username_error(self) -> None:
        respx.post(AUTHENTICATE_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "callbacks": [
                        {
                            "type": "TextOutputCallback",
                            "output": [{"value": "User Not Found"}],
                            "input": [],
                        }
                    ]
                },
            )
        )
        async with httpx.AsyncClient() as client:
            with pytest.raises(InvalidUsernameError):
                await _perform_authentication(client, "bad@x.com", "pass")

    @respx.mock
    async def test_raises_login_error_on_non_200(self) -> None:
        respx.post(AUTHENTICATE_URL).mock(return_value=httpx.Response(401, text="Unauthorized"))
        async with httpx.AsyncClient() as client:
            with pytest.raises(LoginError):
                await _perform_authentication(client, "u@x.com", "p")


class TestPerformAuthorization:
    @respx.mock
    async def test_extracts_code_from_redirect(self) -> None:
        respx.get(AUTHORIZE_URL).mock(
            return_value=httpx.Response(
                302,
                headers={"location": "com.toyota.oneapp:/oauth2Callback?code=myauthcode&state=abc"},
            )
        )
        async with httpx.AsyncClient() as client:
            code = await _perform_authorization(client, "my-token-id")
        assert code == "myauthcode"

    @respx.mock
    async def test_raises_login_error_on_non_302(self) -> None:
        respx.get(AUTHORIZE_URL).mock(return_value=httpx.Response(200, text="OK"))
        async with httpx.AsyncClient() as client:
            with pytest.raises(LoginError):
                await _perform_authorization(client, "token")

    @respx.mock
    async def test_raises_login_error_when_no_code(self) -> None:
        respx.get(AUTHORIZE_URL).mock(
            return_value=httpx.Response(
                302,
                headers={"location": "com.toyota.oneapp:/oauth2Callback?state=abc"},
            )
        )
        async with httpx.AsyncClient() as client:
            with pytest.raises(LoginError):
                await _perform_authorization(client, "token")


class TestRetrieveTokens:
    @respx.mock
    async def test_returns_token_response(self) -> None:
        respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
        async with httpx.AsyncClient() as client:
            result = await _retrieve_tokens(client, "mycode")
        assert result["access_token"] == "new_access_token"

    @respx.mock
    async def test_raises_login_error_on_failure(self) -> None:
        respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(400, text="Bad Request"))
        async with httpx.AsyncClient() as client:
            with pytest.raises(LoginError):
                await _retrieve_tokens(client, "code")


class TestRefreshTokens:
    @respx.mock
    async def test_returns_new_token_data_on_success(self) -> None:
        respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
        result = await _refresh_tokens("old_refresh_token", "user@x.com")
        assert result["access_token"] == "new_access_token"
        assert result["username"] == "user@x.com"

    @respx.mock
    async def test_raises_token_expired_on_4xx(self) -> None:
        respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(401, text="Unauthorized"))
        with pytest.raises(TokenExpiredError):
            await _refresh_tokens("bad_refresh", "u@x.com")

    @respx.mock
    async def test_raises_login_error_on_5xx(self) -> None:
        respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(500, text="Server Error"))
        with pytest.raises(LoginError):
            await _refresh_tokens("refresh", "u@x.com")


class TestStatus:
    def test_returns_unauthenticated_when_no_file(self, tmp_auth_path: Path) -> None:
        result = status(tmp_auth_path)
        assert result["authenticated"] is False
        assert result["username"] is None
        assert result["expires_at"] is None
        assert result["expired"] is None

    def test_returns_authenticated_for_valid_token(self, valid_token_file: Path) -> None:
        result = status(valid_token_file)
        assert result["authenticated"] is True
        assert result["username"] == "test@example.com"
        assert result["expired"] is False

    def test_returns_expired_true_for_expired_token(self, expired_token_file: Path) -> None:
        result = status(expired_token_file)
        assert result["authenticated"] is True
        assert result["expired"] is True

    def test_handles_bad_json_gracefully(self, tmp_auth_path: Path) -> None:
        tmp_auth_path.write_text("not json")
        result = status(tmp_auth_path)
        assert result["authenticated"] is False


class TestLogout:
    def test_deletes_token_file(self, valid_token_file: Path) -> None:
        result = logout(valid_token_file)
        assert result is True
        assert not valid_token_file.exists()

    def test_returns_false_when_no_file(self, tmp_auth_path: Path) -> None:
        result = logout(tmp_auth_path)
        assert result is False


VEHICLE_GUID_URL = "https://ctpa-oneapi.tceu-ctp-prd.toyotaconnectedeurope.io/v2/vehicle/guid"

AUTH_CALLBACKS_RESPONSE = {
    "callbacks": [
        {
            "type": "NameCallback",
            "output": [{"value": "User Name"}],
            "input": [{"value": ""}],
        },
        {
            "type": "PasswordCallback",
            "output": [{"value": ""}],
            "input": [{"value": ""}],
        },
    ]
}


def _mock_full_auth_flow(token_id: str = "tok123", auth_code: str = "authcode123") -> None:
    """Set up respx mocks for the full 3-step OAuth2 flow."""
    respx.post(AUTHENTICATE_URL).mock(
        side_effect=[
            httpx.Response(200, json=AUTH_CALLBACKS_RESPONSE),
            httpx.Response(200, json={"tokenId": token_id}),
        ]
    )
    respx.get(AUTHORIZE_URL).mock(
        return_value=httpx.Response(
            302,
            headers={"location": f"com.toyota.oneapp:/oauth2Callback?code={auth_code}"},
        )
    )
    respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))


class TestLogin:
    @respx.mock
    async def test_full_login_flow_writes_file(self, tmp_auth_path: Path) -> None:
        _mock_full_auth_flow()
        # Vehicle listing — no vehicles (zero-vehicle path)
        respx.get(VEHICLE_GUID_URL).mock(return_value=httpx.Response(200, json={"payload": []}))

        result = await login("user@example.com", "password123", tmp_auth_path)

        assert tmp_auth_path.exists()
        perms = oct(stat.S_IMODE(os.stat(tmp_auth_path).st_mode))
        assert perms == "0o600"
        assert result["username"] == "user@example.com"
        assert result["access_token"] == "new_access_token"

    @respx.mock
    async def test_login_sets_default_vin_for_single_vehicle(
        self, tmp_auth_path: Path, tmp_config_path: Path
    ) -> None:
        _mock_full_auth_flow()
        respx.get(VEHICLE_GUID_URL).mock(
            return_value=httpx.Response(
                200,
                json={"payload": [{"vin": "VIN123SINGLE0000000", "alias": "My Car"}]},
            )
        )

        result = await login("user@example.com", "password123", tmp_auth_path, tmp_config_path)

        # auto_vin_message must be present in the returned dict
        assert "auto_vin_message" in result
        assert "VIN123SINGLE0000000" in result["auto_vin_message"]

        # default_vin must be persisted in the config file
        config = json.loads(tmp_config_path.read_text())
        assert config["default_vin"] == "VIN123SINGLE0000000"

    @respx.mock
    async def test_login_does_not_set_vin_for_multiple_vehicles(
        self, tmp_auth_path: Path, tmp_config_path: Path
    ) -> None:
        _mock_full_auth_flow()
        respx.get(VEHICLE_GUID_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "payload": [
                        {"vin": "VIN_A000000000000001", "alias": "Car A"},
                        {"vin": "VIN_B000000000000002", "alias": "Car B"},
                    ]
                },
            )
        )

        result = await login("user@example.com", "password123", tmp_auth_path, tmp_config_path)

        assert "auto_vin_message" not in result
        assert not tmp_config_path.exists()

    @respx.mock
    async def test_login_does_not_set_vin_for_zero_vehicles(
        self, tmp_auth_path: Path, tmp_config_path: Path
    ) -> None:
        _mock_full_auth_flow()
        respx.get(VEHICLE_GUID_URL).mock(return_value=httpx.Response(200, json={"payload": []}))

        result = await login("user@example.com", "password123", tmp_auth_path, tmp_config_path)

        assert "auto_vin_message" not in result
        assert not tmp_config_path.exists()

    @respx.mock
    async def test_login_succeeds_even_when_vehicle_api_fails(
        self, tmp_auth_path: Path, tmp_config_path: Path
    ) -> None:
        _mock_full_auth_flow()
        respx.get(VEHICLE_GUID_URL).mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )

        result = await login("user@example.com", "password123", tmp_auth_path, tmp_config_path)

        # Login succeeds; no auto_vin_message; config not written
        assert result["access_token"] == "new_access_token"
        assert "auto_vin_message" not in result
        assert not tmp_config_path.exists()


class TestGetValidToken:
    async def test_returns_token_when_not_expired(self, valid_token_file: Path) -> None:
        result = await get_valid_token(valid_token_file)
        assert result["access_token"] == "access_token_value"

    async def test_raises_not_authenticated_when_no_file(self, tmp_auth_path: Path) -> None:
        with pytest.raises(NotAuthenticatedError):
            await get_valid_token(tmp_auth_path)

    @respx.mock
    async def test_refreshes_token_when_expired(self, expired_token_file: Path) -> None:
        respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
        result = await get_valid_token(expired_token_file)
        assert result["access_token"] == "new_access_token"
        # Verify file was updated
        data = json.loads(expired_token_file.read_text())
        assert data["access_token"] == "new_access_token"

    @respx.mock
    async def test_raises_token_expired_when_refresh_fails_and_no_env(
        self, expired_token_file: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("TOYOTA_USERNAME", raising=False)
        monkeypatch.delenv("TOYOTA_PASSWORD", raising=False)
        respx.post(ACCESS_TOKEN_URL).mock(return_value=httpx.Response(401, text="Unauthorized"))
        with pytest.raises(TokenExpiredError):
            await get_valid_token(expired_token_file)

    @respx.mock
    async def test_re_auths_via_env_vars_when_refresh_fails(
        self, expired_token_file: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("TOYOTA_USERNAME", "env@example.com")
        monkeypatch.setenv("TOYOTA_PASSWORD", "envpassword")

        # Refresh attempt fails
        respx.post(ACCESS_TOKEN_URL).mock(
            side_effect=[
                httpx.Response(401, text="Unauthorized"),  # refresh fails
                httpx.Response(200, json=TOKEN_RESPONSE),  # token exchange succeeds
            ]
        )
        # Authenticate step
        respx.post(AUTHENTICATE_URL).mock(
            side_effect=[
                httpx.Response(
                    200,
                    json={
                        "callbacks": [
                            {
                                "type": "NameCallback",
                                "output": [{"value": "User Name"}],
                                "input": [{"value": ""}],
                            },
                            {
                                "type": "PasswordCallback",
                                "output": [{"value": ""}],
                                "input": [{"value": ""}],
                            },
                        ]
                    },
                ),
                httpx.Response(200, json={"tokenId": "newtok"}),
            ]
        )
        respx.get(AUTHORIZE_URL).mock(
            return_value=httpx.Response(
                302,
                headers={"location": "com.toyota.oneapp:/oauth2Callback?code=newcode"},
            )
        )

        result = await get_valid_token(expired_token_file)
        assert result["access_token"] == "new_access_token"
