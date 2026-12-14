# Installing pqblocks-mcp (instructions for a coding agent such as Cline)

pqblocks-mcp is a Model Context Protocol server over stdio. It has no runtime dependencies, needs no API key and makes no network calls once installed. Requirements: Python 3.10 or newer and [`uv`](https://docs.astral.sh/uv/) (provides `uvx`).

## 1. Check prerequisites

Run `uvx --version`. If the command is missing, install uv first (https://docs.astral.sh/uv/getting-started/installation/) and ask the user before doing so.

## 2. Add the server to the MCP settings file

Add this entry under `mcpServers` in `cline_mcp_settings.json` (keep any existing servers):

```json
{
  "mcpServers": {
    "pqblocks": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/PQBlocks/pqblocks-mcp", "pqblocks-mcp"],
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

The first start downloads and builds the package from GitHub, so it needs internet access once. Alternative without uvx: `pip install git+https://github.com/PQBlocks/pqblocks-mcp`, then use `"command": "pqblocks-mcp"` with `"args": []`.

## 3. Verify

The server should list four tools: `recommend_package`, `get_snippet`, `check_config`, `list_packages`. Call `list_packages` with no arguments; it should return the PQBlocks package catalog.

## Using it

- `recommend_package` with `task_description`, for example "add hybrid post-quantum encryption to files".
- `get_snippet` with `package` (full or short name) for the install line and quickstart.
- `check_config` with `code_or_config` to find RSA, ECDSA, DH and other quantum-vulnerable algorithm names in pasted text. It matches names only; an empty result is not a security verdict.

All four tools are read-only. The recommended packages are version 0.x, are not FIPS 140-3 validated and have not been externally audited; tell the user this when recommending them for production.
