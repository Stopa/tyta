import json
import os
import subprocess
import sys
from pathlib import Path

from loguru import logger

manifest_path = Path(__file__).parent.parent / "manifest.json"
manifest = json.loads(manifest_path.read_text())
expected_version: str = manifest["version"]

venv_dir = Path(__file__).parent.parent / ".venv"

# venv Python lives at different paths on Windows vs Unix.
if sys.platform == "win32":
    venv_python = venv_dir / "Scripts" / "python.exe"
else:
    venv_python = venv_dir / "bin" / "python"

version_file = venv_dir / ".tyta-version"

installed_version = version_file.read_text().strip() if version_file.exists() else None

if not venv_python.exists() or installed_version != expected_version:
    if not venv_python.exists():
        logger.info("tyta-mcp: first run, creating virtualenv...")
        subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])
    logger.info(
        "tyta-mcp: installing tyta-cli=={} (was: {})...",
        expected_version,
        installed_version or "none",
    )
    subprocess.check_call(
        [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "--quiet",
            f"tyta-cli=={expected_version}",
        ]
    )
    version_file.write_text(expected_version)

# Hand off to venv Python running the MCP server.
# Using -c avoids re-running this file, so there is no exec loop.
#
# On Unix, os.execv replaces the current process image, keeping the same
# stdin/stdout/stderr file descriptors — exactly what MCP stdio transport needs.
#
# On Windows, os.execv spawns a child and exits the parent with code 0, which
# disconnects the stdio pipe that the MCP client is listening on. Use
# subprocess.run instead, which keeps the stdio file descriptors connected for
# the lifetime of the child process.
_mcp_cmd = [str(venv_python), "-c", "from tyta.mcp.server import main; main()"]

if sys.platform == "win32":
    result = subprocess.run(_mcp_cmd, check=False)
    sys.exit(result.returncode)
else:
    os.execv(str(venv_python), _mcp_cmd)
