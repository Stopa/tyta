import os
import subprocess
import sys
from pathlib import Path

# Venv lives alongside this script so it survives across re-installs
venv_dir = Path(__file__).parent.parent / ".venv"
venv_python = venv_dir / "bin" / "python"

if not venv_python.exists():
    print("tyta-mcp: creating venv and installing tyta-cli...", file=sys.stderr)
    subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])
    subprocess.check_call([str(venv_python), "-m", "pip", "install", "--quiet", "tyta-cli"])

# Re-exec with venv Python if we're not already in it
if Path(sys.executable).resolve() != venv_python.resolve():
    os.execv(str(venv_python), [str(venv_python)] + sys.argv)

from tyta.mcp.server import main  # noqa: E402

main()
