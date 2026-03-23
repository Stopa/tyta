"""Tests for mytoyota.core.envelope."""

from __future__ import annotations

from mytoyota.core.envelope import error, ok


class TestOk:
    def test_basic_ok(self) -> None:
        result = ok({"key": "value"})
        assert result["ok"] is True
        assert result["warnings"] == []
        assert result["data"] == {"key": "value"}

    def test_ok_with_warnings(self) -> None:
        result = ok({"k": "v"}, warnings=["something happened"])
        assert result["ok"] is True
        assert result["warnings"] == ["something happened"]

    def test_ok_with_none_data(self) -> None:
        result = ok(None)
        assert result["ok"] is True
        assert result["data"] is None

    def test_ok_with_list_data(self) -> None:
        result = ok([1, 2, 3])
        assert result["data"] == [1, 2, 3]

    def test_ok_empty_warnings_by_default(self) -> None:
        result = ok({})
        assert result["warnings"] == []


class TestError:
    def test_basic_error(self) -> None:
        result = error("not_authenticated", "Not authenticated.")
        assert result["ok"] is False
        assert result["error"]["code"] == "not_authenticated"
        assert result["error"]["message"] == "Not authenticated."

    def test_error_has_no_data_key(self) -> None:
        result = error("token_expired", "Token expired.")
        assert "data" not in result

    def test_all_error_codes(self) -> None:
        codes = [
            "not_authenticated",
            "token_expired",
            "api_error",
            "vehicle_not_found",
            "no_vehicles",
            "invalid_config",
            "invalid_input",
            "unknown_error",
        ]
        for code in codes:
            result = error(code, f"Message for {code}")
            assert result["error"]["code"] == code
