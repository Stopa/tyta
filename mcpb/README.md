# tyta MCPB Bundle

This directory contains the MCPB (MCP Bundle) distribution artifact for tyta-cli. It enables
single-click installation in Claude Desktop without requiring users to install Python, run CLI
commands, or edit config files manually.

## What is an MCPB bundle?

An MCPB bundle is a zip archive that Claude Desktop (and other MCPB-compatible clients) can install
directly. The client reads `manifest.json`, prompts the user for any `user_config` fields
(in this case Toyota account credentials), and wires up the MCP server automatically.

## Bundle contents

```
mcpb/
  manifest.json     # MCPB manifest (v0.3)
  pyproject.toml    # Lists tyta-cli as a uv dependency
  server/
    main.py         # Entry point: runs tyta.mcp.server.main()
  README.md         # This file
```

## How to pack the bundle

From the project root, create the zip archive:

```bash
cd mcpb
zip -r ../tyta-cli.mcpb manifest.json pyproject.toml server/ README.md
```

The resulting `tyta-cli.mcpb` file can be shared and installed directly.

## How to install in Claude Desktop

1. Open Claude Desktop.
2. Go to **Settings > Extensions** (or use the installation dialog).
3. Drag and drop `tyta-cli.mcpb` into the dialog, or use **Install from file**.
4. Claude Desktop will prompt you to enter your **Toyota Account Email** and **Toyota Account Password**.
5. The credentials are stored securely and passed as `TOYOTA_USERNAME` / `TOYOTA_PASSWORD` env vars
   to the MCP server on each run.

No `tyta auth login` step is needed — the server auto-authenticates on the first tool call using
the credentials you entered during installation.

## How the server authenticates

The MCP server receives `TOYOTA_USERNAME` and `TOYOTA_PASSWORD` via environment variables set by
Claude Desktop from your saved user config. On the first tool call, if no cached token file exists,
`tyta.mcp.tools._get_client()` performs a full OAuth2 login and caches the resulting token
at `~/.config/tyta-cli/auth.json`. Subsequent calls reuse the cached token and refresh it
automatically when it expires.

## Dependencies

The `uv` runtime (managed by Claude Desktop) installs `tyta-cli` from PyPI into an isolated
environment before starting the server. No user Python installation is required.
