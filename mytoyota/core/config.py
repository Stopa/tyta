"""Config file load/save and path resolution."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "mytoyota-cli" / "config.json"


def get_config_path(override: str | None = None) -> Path:
    """Resolve config file path.

    Precedence: override argument > TOYOTA_CONFIG_FILE env var > default.

    Args:
        override: Explicit path override (e.g. from --config-file flag).

    Returns:
        Resolved config file path.

    """
    if override:
        return Path(override)
    env = os.environ.get("TOYOTA_CONFIG_FILE")
    if env:
        return Path(env)
    return DEFAULT_CONFIG_PATH


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Load config from disk.

    Args:
        path: Path to config file. Uses resolved default if None.

    Returns:
        Config dict. Returns empty dict if file does not exist.

    Raises:
        json.JSONDecodeError: If file exists but is not valid JSON.

    """
    resolved = path or get_config_path()
    if not resolved.exists():
        return {}
    return json.loads(resolved.read_text())


def save_config(config: dict[str, Any], path: Path | None = None) -> None:
    """Save config to disk.

    Args:
        config: Config dict to write.
        path: Path to config file. Uses resolved default if None.

    """
    resolved = path or get_config_path()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(json.dumps(config, indent=2))
