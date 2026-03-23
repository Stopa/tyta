"""Tests for mytoyota.core.config."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mytoyota.core.config import get_config_path, load_config, save_config


class TestGetConfigPath:
    def test_returns_default_when_no_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("TOYOTA_CONFIG_FILE", raising=False)
        path = get_config_path()
        assert path == Path.home() / ".config" / "mytoyota-cli" / "config.json"

    def test_uses_env_var(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("TOYOTA_CONFIG_FILE", str(tmp_path / "my_config.json"))
        path = get_config_path()
        assert path == tmp_path / "my_config.json"

    def test_override_wins_over_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("TOYOTA_CONFIG_FILE", str(tmp_path / "env_config.json"))
        path = get_config_path(override=str(tmp_path / "override_config.json"))
        assert path == tmp_path / "override_config.json"

    def test_override_wins_over_default(self, tmp_path: Path) -> None:
        path = get_config_path(override=str(tmp_path / "config.json"))
        assert path == tmp_path / "config.json"


class TestLoadConfig:
    def test_returns_empty_dict_when_file_missing(self, tmp_config_path: Path) -> None:
        result = load_config(tmp_config_path)
        assert result == {}

    def test_returns_config_data(self, tmp_config_path: Path) -> None:
        tmp_config_path.write_text(json.dumps({"default_vin": "VIN123"}))
        result = load_config(tmp_config_path)
        assert result["default_vin"] == "VIN123"

    def test_raises_json_error_on_bad_file(self, tmp_config_path: Path) -> None:
        tmp_config_path.write_text("not valid json {{{")
        with pytest.raises(json.JSONDecodeError):
            load_config(tmp_config_path)

    def test_loads_complex_config(self, tmp_config_path: Path) -> None:
        config = {"default_vin": "ABC123", "extra_key": "extra_value"}
        tmp_config_path.write_text(json.dumps(config))
        result = load_config(tmp_config_path)
        assert result == config


class TestSaveConfig:
    def test_saves_config_to_file(self, tmp_config_path: Path) -> None:
        save_config({"default_vin": "VIN456"}, tmp_config_path)
        assert tmp_config_path.exists()
        data = json.loads(tmp_config_path.read_text())
        assert data["default_vin"] == "VIN456"

    def test_creates_parent_dirs(self, tmp_path: Path) -> None:
        deep_path = tmp_path / "a" / "b" / "config.json"
        save_config({"k": "v"}, deep_path)
        assert deep_path.exists()

    def test_overwrites_existing_file(self, tmp_config_path: Path) -> None:
        save_config({"default_vin": "OLD"}, tmp_config_path)
        save_config({"default_vin": "NEW"}, tmp_config_path)
        data = json.loads(tmp_config_path.read_text())
        assert data["default_vin"] == "NEW"

    def test_roundtrip_load_save(self, tmp_config_path: Path) -> None:
        original = {"default_vin": "TESTVINGOOD"}
        save_config(original, tmp_config_path)
        loaded = load_config(tmp_config_path)
        assert loaded == original
