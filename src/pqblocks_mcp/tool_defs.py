"""Tool definitions as agents (and registries) see them. One source for the stdio and SDK transports.

Every statement here is checked against the code by tests/test_tool_defs.py.
"""

from typing import Any, Dict, List

from .catalog import _MAX_FINDINGS, _MAX_INPUT_CHARS

_HINTS = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
_STR = {"type": "string"}


def _prop(description: str, examples: List[str], **extra: Any) -> Dict[str, Any]:
    return {"type": "string", "description": description, "examples": examples, **extra}


def _tool(name: str, title: str, description: str, properties: Dict[str, Any], required: List[str],
          output: Dict[str, Any] = None) -> Dict[str, Any]:
    tool = {"name": name, "title": title, "description": description,
            "inputSchema": {"type": "object", "properties": properties, "required": required,
                            "additionalProperties": False},
            "annotations": {"title": title, **_HINTS}}
    if output is not None:
        tool["outputSchema"] = {"type": "object", "properties": output}
    return tool


_ERROR = {"type": "string", "description": "Present instead of the other fields when the call failed."}

TOOLS: List[Dict[str, Any]] = [
    _tool(
        "recommend_package", "Recommend a PQBlocks package for a task",
        "Maps a plain-language task (for example 'sign JWTs with ML-DSA', 'find RSA in my repo', 'solve a QUBO') "
        "to the best-matching PQBlocks package and returns its install line, import name, a quickstart that was "
        "executed against the package when the catalog was built, a docs link and up to two alternatives. Use it "
        "when you do not yet know which package fits. If you already know the package name use get_snippet "
        "(adds example scripts, all doc links and warnings); to browse every package use list_packages; to audit "
        "code you already have use check_config. Read-only, offline, deterministic keyword and intent matching "
        "over the bundled catalog (no network, no model call). If nothing matches it still succeeds, with "
        "recommended_package null and an empty alternatives list.",
        {"task_description": _prop("What you want to do, in plain words; name the algorithm or goal if you know it.",
                                   ["sign JWTs with ML-DSA", "find RSA in my repo", "solve a QUBO"])},
        ["task_description"],
        {"recommended_package": {"type": ["string", "null"],
                                 "description": "Best-matching package name, e.g. pqblocks-jose; null when nothing matches."},
         "why": {"type": "string", "description": "The package's one-line summary, or the no-match message."},
         "use_when": {"type": "string", "description": "The package README's 'use it' sentence; may be empty."},
         "area": {"type": "string", "description": "Catalog area, e.g. 'PQ cryptography'."},
         "kind": {"type": "string", "description": "'pq' for post-quantum packages, 'optimizer' for quantum-inspired solvers."},
         "install": {"type": "string", "description": "Install command."},
         "import": {"type": "string", "description": "Python import name."},
         "quickstart": {"type": "string", "description": "README quickstart code, executed when the catalog was built."},
         "docs": {"type": "string", "description": "URL of the package README."},
         "alternatives": {"type": "array", "description": "Up to two next-best packages.",
                          "items": {"type": "object", "required": ["package", "summary"],
                                    "properties": {"package": _STR, "summary": _STR}}}}),
    _tool(
        "get_snippet", "Get the install line and quickstart for a PQBlocks package",
        "Returns the install line, import name and README quickstart code for one PQBlocks package you have "
        "already identified, plus example-script URLs, documentation links, a needs_liboqs flag and a warning "
        "when the quickstart uses a fixed seed. The quickstart was executed against the package when the catalog "
        "was built, so use it as written rather than guessing an API. Use recommend_package instead when you only "
        "have a task description, and list_packages to see valid names. Read-only and offline. Only Python "
        "quickstarts exist: any other framework value returns the same Python code with an explanatory note "
        "field. An unknown package returns an error result (isError true) that lists every valid package name.",
        {"package": _prop("One PQBlocks package: the full name, the short name without the 'pqblocks-' prefix, or "
                          "the repository name. Case-insensitive; underscores count as hyphens.",
                          ["pqblocks-jose", "scan", "hybrid-sdk"]),
         "framework": _prop("Optional label for the framework you will call it from. Only Python quickstarts are "
                            "published: any value other than 'python' returns the same Python code plus a note.",
                            ["python", "fastapi"], default="python")},
        ["package"],
        {"package": _STR,
         "install": {"type": "string", "description": "Install command."},
         "import": {"type": "string", "description": "Python import name."},
         "code": {"type": "string", "description": "README quickstart, executed when the catalog was built."},
         "verified": {"type": "boolean", "description": "True when the quickstart was executed."},
         "needs_liboqs": {"type": "boolean", "description": "True when the package needs the liboqs native library."},
         "examples": {"type": "array", "items": _STR, "description": "URLs of example scripts."},
         "docs": {"type": "object", "additionalProperties": _STR,
                  "description": "Document file name to URL, e.g. README.md, SECURITY_NOTES.md."},
         "warning": {"type": "string", "description": "Present only when the quickstart passes a fixed seed."},
         "note": {"type": "string", "description": "Present only when framework is not python."},
         "error": _ERROR}),
    _tool(
        "check_config", "Scan code or config for quantum-vulnerable cryptography",
        "Scans text you pass in (source code or configuration, not a file path or URL) for quantum-vulnerable "
        "public-key algorithms (RSA, ECDSA, ECDH and NIST curves, Diffie-Hellman, DSA, and X25519 or Ed25519 not "
        "paired with an adjacent ML-KEM or ML-DSA name) and classically weak ones (MD5, SHA-1, 3DES, AES-128). "
        "Returns 1-based line numbers, the matched text, severity (high or medium), the recommended replacement "
        "and the PQBlocks packages that implement it. Use it on snippets or single files you can paste; for a "
        "whole repository use the pqblocks-scan package (find it with recommend_package). Read-only and offline; "
        "nothing is executed. Name matching only: an empty result is not a security or compliance verdict, "
        "because algorithms chosen at runtime or hidden behind library defaults are invisible. "
        f"Input over {_MAX_INPUT_CHARS:,} characters is rejected with an error result. At most {_MAX_FINDINGS} "
        "findings are returned; findings_count still holds the true total and truncated is true when capped.",
        {"code_or_config": _prop(f"The source code or configuration text to scan, pasted inline (not a file path). "
                                 f"Up to {_MAX_INPUT_CHARS:,} characters.",
                                 ["key = rsa.generate_private_key(public_exponent=65537, key_size=2048)",
                                  "ssl_ecdh_curve prime256v1;"])},
        ["code_or_config"],
        {"no_known_patterns_found": {"type": "boolean"},
         "findings_count": {"type": "integer", "description": "True total, even when findings is capped."},
         "truncated": {"type": "boolean", "description": "True when findings_count exceeds the findings returned."},
         "findings": {"type": "array", "items": {"type": "object", "properties": {
             "line": {"type": "integer", "description": "1-based line number."},
             "match": {"type": "string", "description": "The matched text."},
             "algorithm": _STR,
             "severity": {"type": "string", "enum": ["high", "medium"]},
             "why": _STR,
             "replace_with": _STR,
             "packages": {"type": "array", "items": _STR,
                          "description": "PQBlocks packages that help; empty for weak-algorithm findings."}}}},
         "next_step": {"type": "string", "description": "Pointer to pqblocks-scan or pqblocks-lint when there are findings."},
         "limits": {"type": "string", "description": "What the scan cannot see."},
         "error": _ERROR}),
    _tool(
        "list_packages", "List the PQBlocks packages",
        "Lists every PQBlocks package in the bundled catalog in one response (no pagination), as an array of "
        "objects with: package, area, kind, summary, version, status, on_pypi (boolean), install and repo. Use it "
        "to browse, or to find exact package names for get_snippet; use recommend_package instead when you have a "
        "task and want one answer. The optional category narrows the list by a case-insensitive substring of the "
        "area, for example 'PQ cryptography', 'Migration & readiness', 'Interoperability', 'Conformance' or "
        "'Quantum-inspired'. Read-only and offline. A category that matches nothing returns an empty array, "
        "not an error.",
        {"category": _prop("Optional. Case-insensitive substring of the package area; omit to list everything.",
                           ["PQ cryptography", "Migration & readiness", "Interoperability", "Conformance",
                            "Quantum-inspired"])},
        []),
]

INSTRUCTIONS = (
    "PQBlocks answers questions about the PQBlocks post-quantum packages from a bundled, offline catalog. "
    "Use recommend_package when you have a task and no package name, get_snippet when you know the package, "
    "check_config to scan pasted code or config for classical-only cryptography, and list_packages to browse. "
    "All tools are read-only. Results are catalog facts and pattern matches, not security or compliance verdicts.")
