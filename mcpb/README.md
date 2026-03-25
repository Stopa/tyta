# tyta MCPB Bundle

This directory contains the MCPB (MCP Bundle) distribution artifact for tyta-cli. It enables
single-click installation in Claude Desktop without requiring users to install Python, run CLI
commands, or edit config files manually.

## What is an MCPB bundle?

An MCPB bundle is a zip archive that Claude Desktop (and other MCPB-compatible clients) can install
directly. The client reads `manifest.json`, prompts the user for any `user_config` fields
(in this case Toyota account credentials), and wires up the MCP server automatically.

See the [MCPB specification](https://github.com/modelcontextprotocol/mcpb) for full documentation
on the bundle format, manifest fields, and how to build your own.

## Bundle contents

```
mcpb/
  manifest.json     # MCPB manifest (v0.3)
  pyproject.toml    # Declares tyta-cli as a dependency (used by the bootstrap)
  server/
    main.py         # Bootstrap: creates a venv, installs tyta-cli, then runs the MCP server
  README.md         # This file
```

## How to install

Download `tyta.mcpb` from the [latest release](https://github.com/Stopa/tyta-cli/releases/latest),
open it in Claude Desktop, and follow the installation dialog.

Claude Desktop will prompt for your **Toyota Account Email** and **Toyota Account Password**.
These are stored securely and passed as environment variables to the MCP server on each run —
no `tyta auth login` step is needed.

## How the server boots

`server/main.py` runs under the system Python 3 that Claude Desktop finds on `PATH`. On first
launch it creates a virtualenv at `.venv/` inside the extension directory, installs `tyta-cli`
from PyPI into it, then replaces itself with the venv Python running the MCP server. Subsequent
launches skip straight to the exec step since the venv already exists.

## How authentication works

The server receives `TOYOTA_USERNAME` and `TOYOTA_PASSWORD` as environment variables set by
Claude Desktop from your saved user config. On the first tool call, if no cached token exists,
`tyta.mcp.tools._get_client()` performs a full login and caches the token at
`~/.config/tyta-cli/auth.json`. Subsequent calls reuse the cached token and refresh it
automatically when it expires.

## Releasing

The `.mcpb` bundle is built and uploaded automatically by the GitHub Actions release workflow —
there is no manual packing step. To cut a new release:

1. Bump `version` in `pyproject.toml`
2. Commit and push to `main`
3. Create a GitHub Release tagged `vX.Y.Z`

The workflow runs tests, publishes to PyPI, packs the bundle with `mcpb pack`, and attaches
`tyta.mcpb` to the release.
