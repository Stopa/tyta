import os
import subprocess
import sys
from pathlib import Path

venv_dir = Path(__file__).parent.parent / ".venv"
venv_python = venv_dir / "bin" / "python"

if not venv_python.exists():
    print("tyta-mcp: first run, installing tyta-cli...", file=sys.stderr)
    subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])
    subprocess.check_call([str(venv_python), "-m", "pip", "install", "--quiet", "tyta-cli"])

# Replace this process with venv Python running the MCP server.
# Using -c avoids re-running this file, so there is no exec loop.
os.execv(
    str(venv_python),
    [str(venv_python), "-c", "from tyta.mcp.server import main; main()"],
)
