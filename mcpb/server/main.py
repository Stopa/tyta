import subprocess
import sys

try:
    from tyta.mcp.server import main
except ImportError:
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--quiet", "tyta-cli"],
    )
    from tyta.mcp.server import main

main()
