# PQBlocks MCP · Post Quantum Blocks

An MCP server that tells AI coding agents which PQBlocks package to use, with install lines and quickstarts verified to run.
Use it in Claude Code, Claude Desktop, Cursor, VS Code or any Model Context Protocol client when you add or migrate post-quantum cryptography, audit code for RSA and ECC, or pick a quantum-inspired solver.
Implements the Model Context Protocol over stdio (protocol versions 2024-11-05, 2025-03-26 and 2025-06-18).

```bash
claude mcp add pqblocks -- uvx --from git+https://github.com/PQBlocks/pqblocks-mcp pqblocks-mcp
```

[![CI](https://github.com/PQBlocks/pqblocks-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/PQBlocks/pqblocks-mcp/actions/workflows/ci.yml)
![Runtime dependencies](https://img.shields.io/badge/runtime%20deps-none-334155?style=flat-square)
![Python](https://img.shields.io/badge/python-%3E%3D3.10-1e40af?style=flat-square)
![Licence](https://img.shields.io/badge/licence-Apache--2.0-334155?style=flat-square)
[![M8ven Score](https://m8ven.ai/badge/mcp/pqblocks-pqblocks-mcp-vqbf6x?v=79aca79d6dff4989a5d9d0ae38c48430)](https://m8ven.ai/mcp/pqblocks-pqblocks-mcp-vqbf6x?s=readme)
[![Docs](https://img.shields.io/badge/docs-docs.pqblocks.org-0e7490?style=flat-square)](https://docs.pqblocks.org/ai/mcp/)
[![Glama score](https://glama.ai/mcp/servers/PQBlocks/pqblocks-mcp/badges/score.svg)](https://glama.ai/mcp/servers/PQBlocks/pqblocks-mcp)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/pqblocks/pqblocks-mcp)
[![TensorBlock MCP index](https://img.shields.io/badge/TensorBlock-MCP%20index-111827?style=flat-square)](https://www.tensorblock.co/mcp/servers/github-pqblocks-pqblocks-mcp-359610b6)
[![All listings](https://img.shields.io/badge/all%20listings-pqblocks.org%2Ffind--us-a78bfa?style=flat-square)](https://pqblocks.org/find-us/)

## Install the desktop bundle

[Download PQBlocks MCP 0.1.1](https://github.com/PQBlocks/pqblocks-mcp/releases/download/v0.1.1/pqblocks-mcp-0.1.1.mcpb) for a desktop client that supports Python MCP bundles. Install Python 3.10 or newer first. The client needs `python3` on macOS and Linux or `python` on Windows. Open the file with your client, review the permissions and enable the extension.

Try asking **“Which package can verify a detached ML-DSA signature in JavaScript? Show the installation command and the documented example.”** Review the package documentation before using suggested code.

The bundle runs a local stdio process with four tools and no third-party Python dependencies. It reads the catalog included in this release. The client may send prompts and tool results to its configured model provider. Never supply private keys, tokens or confidential files.

The desktop snapshot stays fixed. Use a newer release to refresh it. To reproduce this bundle, check out the release tag and run `python3 -IS scripts/build_mcpb.py`. Compare its SHA-256 digest with `packages[0].fileSha256` in [server.json](server.json) at the same tag.

## Why PQBlocks MCP

Ask an assistant to "add post-quantum encryption" and it will often invent a function name. This server answers from a catalog generated from the PQBlocks packages themselves, in which **every quickstart was executed against its package** before it was written. The agent gets a real package, the install line that works today and code that runs.

```mermaid
flowchart LR
    A["Agent: 'sign JWTs with ML-DSA'"] -->|recommend_package| S[pqblocks-mcp]
    S --> C[(catalog.json<br/>every package<br/>quickstarts executed)]
    S -->|package · install · import · quickstart · docs| A
    A -->|get_snippet / check_config| S
```

## Install

| Client | Configuration |
|---|---|
| **Claude Code** | `claude mcp add pqblocks -- uvx --from git+https://github.com/PQBlocks/pqblocks-mcp pqblocks-mcp` |
| **Claude Desktop** | `claude_desktop_config.json` → `"pqblocks": {"command": "uvx", "args": ["--from", "git+https://github.com/PQBlocks/pqblocks-mcp", "pqblocks-mcp"]}` under `mcpServers` |
| **Cursor** | `.cursor/mcp.json` → same entry under `mcpServers` |
| **VS Code** | `.vscode/mcp.json` → `"pqblocks": {"type": "stdio", "command": "uvx", "args": ["--from", "git+https://github.com/PQBlocks/pqblocks-mcp", "pqblocks-mcp"]}` under `servers` |
| **Any client, with pip** | `pip install git+https://github.com/PQBlocks/pqblocks-mcp`, then run `pqblocks-mcp` |

The server has **no runtime dependencies**: it speaks MCP over stdio with its own small JSON-RPC implementation. Install the `sdk` extra (`pqblocks-mcp[sdk]`) to use the official MCP Python SDK transport instead.

## Try it on Glama

pqblocks-mcp is listed on [Glama](https://glama.ai/mcp/servers/PQBlocks/pqblocks-mcp). There you can browse the server's tools and check its quality score, and test it online with [MCP Inspector](https://glama.ai/mcp/inspector).

<a href="https://glama.ai/mcp/servers/PQBlocks/pqblocks-mcp"><img width="380" height="200" src="https://glama.ai/mcp/servers/PQBlocks/pqblocks-mcp/badges/card.svg" alt="pqblocks-mcp MCP server" /></a>

## Usage

### Tools

All four tools are read-only, offline and idempotent: they read the bundled catalog, make no network calls and execute nothing.

| Tool | Input | Use it when | Returns |
|---|---|---|---|
| `recommend_package` | `task_description` | You have a task and no package name yet | Best package, why, install, import, executed quickstart, docs, up to two alternatives; `recommended_package` is null when nothing matches |
| `get_snippet` | `package` (full name, short name or repo name), `framework` (optional; only Python quickstarts exist) | You know the package and want its code | Install, import, executed quickstart, example scripts, evidence documents, warnings; an unknown package returns an error listing the valid names |
| `check_config` | `code_or_config` (pasted text, up to 256,000 characters) | You want to scan a snippet or file for RSA, ECDSA, ECDH / NIST curves, DH, DSA, lone X25519 / Ed25519, MD5, SHA-1, 3DES, AES-128 | Line-numbered findings with replacements and packages; at most 200 findings, `findings_count` is the true total. An empty result is not a compliance or security verdict |
| `list_packages` | `category` (optional area substring) | You want to browse or find exact package names | All packages with area, version, status, install line (one response, no pagination) |

Results are also returned as `structuredContent` for `recommend_package`, `get_snippet` and `check_config`; their `outputSchema` is in `tools/list`.

### From Python

The tools are plain functions too:

```python
from pqblocks_mcp.server import check_config, recommend_package

print(recommend_package("find RSA usage in my repo")["recommended_package"])   # pqblocks-scan
for f in check_config('key = rsa.generate_private_key(key_size=2048)')["findings"]:
    print(f["line"], f["algorithm"], "->", f["replace_with"])
```

## API reference

| Function | Signature |
|---|---|
| `recommend_package` | `(task_description: str) -> dict` |
| `get_snippet` | `(package: str, framework: str = "python") -> dict` |
| `check_config` | `(code_or_config: str) -> dict` |
| `list_packages` | `(category: str \| None = None) -> list[dict]` |
| `main` | Console entry point `pqblocks-mcp`; `--stdio-fallback` forces the built-in transport |

## Security notes

- The server reads only its bundled catalog. It makes no network calls and executes no code it receives.
- `check_config` is a pattern match on algorithm names. It cannot see algorithms chosen at runtime or hidden behind library defaults, and it says so in every response. Use [`pqblocks-scan`](https://docs.pqblocks.org/packages/scan/) for a whole repository.
- Recommendations point to pre-1.0 packages that are not FIPS 140-3 / CMVP validated or externally audited; each package's `SECURITY_NOTES.md` has the details.

## Verification

- `tests/test_server.py` checks that every catalog entry is verified and parses, that 23 realistic tasks route to the right package, that a package is never recommended for something its README says it does not do, that the config checker has no false positives on hybrid names, and the full stdio protocol (initialize, notifications, tools/list, tools/call, errors, ping).
- The catalog is built in the [`pqblocks.github.io`](https://github.com/PQBlocks/pqblocks.github.io) repository, which runs every quickstart, and synced here every six hours by `.github/workflows/sync-catalog.yml` after the tests pass. New packages appear without a code change.

```bash
pip install -e ".[test]" && pytest -q
```

## Part of PQBlocks

[PQBlocks](https://pqblocks.org) builds verified building blocks for the post-quantum era. See also [`pqblocks-skills`](https://github.com/PQBlocks/pqblocks-skills) (Claude skill, Cursor rule, AGENTS.md) and the [package catalog](https://docs.pqblocks.org/packages/). Licensed under Apache-2.0.
