# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses semantic versioning.

## [Unreleased]

## [0.1.1] - 2027-01-01

### Added
- Reproducible Python desktop bundle, offline installation test and MCP Registry metadata.

### Changed
- The `sdk` extra now requires `mcp>=1.30,<2`, the version the SDK transport is tested with.

### Fixed
- The built-in stdio server (the `--stdio-fallback` loop) no longer exits on malformed input (non-object JSON, bad UTF-8, deeply nested JSON, wrong
  `params` types). It answers with JSON-RPC errors -32700, -32600 and -32602 and keeps serving. Lines over 1 MB
  are refused.
- `check_config` no longer returns `compliant`, which read as a pass. It returns `no_known_patterns_found`
  and says an empty result is not a verdict. Input over 256,000 characters is refused and at most 200 findings
  are returned, with `truncated` set when there are more.
- `check_config` now recognises `RS256`/`PS256`, `genrsa`, `EdDSA`, `AES_128` and `sha_1`, and no longer flags
  X25519 or Ed25519 written as a hybrid, with ML-KEM, Kyber, ML-DSA or Dilithium right next to it.
- Logging is configured when the server starts, not when the module is imported.
- `NOTICE` named the wrong project.

### Added
- Tool definitions an agent can pick from: a title, a description that says when to use the tool and when to use a
  sibling instead, a description and examples for every parameter, read-only annotations, and an `outputSchema`
  with `structuredContent` for `recommend_package`, `get_snippet` and `check_config`. The stdio and SDK transports
  share one definition (`tool_defs.py`) and a test checks that every returned field is declared.
- Server `instructions` in the `initialize` result, and a `glama.json` naming the maintainer.
- Tests for hostile input, argument validation and the install-line allowlist; Python 3.14 in the CI matrix.

### Changed
- The package catalog is generated from the package repositories and synced from
  https://pqblocks.github.io/catalog.json on a schedule, so new packages appear automatically. Every quickstart is executed against its package before it is
  written; the test suite fails if any entry is unverified.
- `recommend_package` ranks packages by their own keywords, topics and summaries plus a small intent
  table, honours what a package's README says it does **not** do, and returns alternatives.
- `get_snippet` returns the executed README quickstart, example scripts and evidence links, warns when a
  quickstart seeds key generation, and no longer returns invented framework code.
- `check_config` matches algorithm names on word boundaries line by line (no more "RSA" inside
  "UNIVERSAL"), accepts the hybrid `X25519MLKEM768`, and adds DSA, lone X25519 / Ed25519, MD5, SHA-1,
  3DES and AES-128.
- Install lines are the ones that work today (PyPI when published, otherwise the GitHub repository).

### Fixed
- The previous catalog described functions that do not exist in the packages (for example
  `encrypt_jwe` / `generate_hybrid_keypair` in `pqblocks-jwe`, which does not encrypt). All snippets now
  come from the packages themselves.
- FastMCP tools are registered under the documented names (`recommend_package`, not
  `mcp_recommend_package`).
- The stdio transport no longer answers notifications, supports `ping`, negotiates the protocol
  version, and marks tool errors with `isError`.
- The SDK extra is pinned to `mcp<2`; v2 renamed FastMCP and the server fell back silently.

## [0.1.0]

### Added
- First release: four MCP tools (`recommend_package`, `get_snippet`, `check_config`, `list_packages`)
  over stdio, with optional FastMCP support.
