"""PQBlocks MCP Server: PQC & Quantum-Inspired Optimization Helper for AI Coding Assistants.

Implements the official Model Context Protocol (MCP) exposing 4 core tools:
- recommend_package: Maps developer task to the optimal PQBlocks library.
- get_snippet: Returns the README quickstart, executed when the catalog was built, with install instructions.
- check_config: Analyzes code/configs to flag classical-only crypto and missing hybrid modes.
- list_packages: Lists every package by area of the post-quantum transition.

Supports both FastMCP and a zero-dependency standard library stdio JSON-RPC protocol.
"""

import sys
import json
import logging
from typing import Dict, Any, Optional, List

from . import catalog
from .tool_defs import INSTRUCTIONS, TOOLS

# stdout carries the protocol; logs go to stderr
logger = logging.getLogger("pqblocks-mcp")
VERSION = "0.1.0"
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")   # newest first
def recommend_package(task_description: str) -> Dict[str, Any]:
    """Recommend the optimal PQBlocks library for a specific post-quantum or optimization task."""
    return catalog.recommend(task_description)


def get_snippet(package: str, framework: Optional[str] = "python") -> Dict[str, Any]:
    """Provide runnable code snippets for a specified PQBlocks package."""
    return catalog.snippet(package, framework)


def check_config(code_or_config: str) -> Dict[str, Any]:
    """Audit code or configuration strings for deprecated classical crypto and policy gaps."""
    return catalog.check_configuration(code_or_config)


def list_packages(category: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all available PQBlocks packages, standards, and install targets."""
    return catalog.list_catalog(category)


# Try initializing FastMCP if available
_fastmcp_app = None
try:
    from typing import Annotated

    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations
    from pydantic import Field

    _fastmcp_app = FastMCP("pqblocks-mcp", instructions=INSTRUCTIONS)
    _BY_NAME = {t["name"]: t for t in TOOLS}

    def _register(name: str, run):
        """Register one tool with the same title, description, hints and parameter docs as the stdio path."""
        tool = _BY_NAME[name]
        return _fastmcp_app.tool(name=name, title=tool["title"], description=tool["description"],
                                 annotations=ToolAnnotations(**tool["annotations"]), structured_output=False)(run)

    def _doc(tool: str, param: str):
        prop = _BY_NAME[tool]["inputSchema"]["properties"][param]
        return Field(description=prop["description"], examples=prop["examples"])

    def _recommend_package(task_description: Annotated[str, _doc("recommend_package", "task_description")]) -> str:
        return json.dumps(recommend_package(task_description), indent=2)

    def _get_snippet(package: Annotated[str, _doc("get_snippet", "package")],
                     framework: Annotated[str, _doc("get_snippet", "framework")] = "python") -> str:
        return json.dumps(get_snippet(package, framework), indent=2)

    def _check_config(code_or_config: Annotated[str, _doc("check_config", "code_or_config")]) -> str:
        return json.dumps(check_config(code_or_config), indent=2)

    def _list_packages(category: Annotated[Optional[str], _doc("list_packages", "category")] = None) -> str:
        return json.dumps(list_packages(category), indent=2)

    for _name, _run in (("recommend_package", _recommend_package), ("get_snippet", _get_snippet),
                        ("check_config", _check_config), ("list_packages", _list_packages)):
        _register(_name, _run)

except ImportError:
    pass


MAX_LINE_BYTES = 1_000_000          # one JSON-RPC message; larger lines are refused, not buffered
_ERR_PARSE, _ERR_REQUEST, _ERR_METHOD, _ERR_PARAMS, _ERR_INTERNAL = -32700, -32600, -32601, -32602, -32603


def _error(req_id: Any, code: int, message: str) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _call_tool(name: Any, args: Dict[str, Any]) -> Dict[str, Any]:
    """Run one tool; raise ValueError on a bad argument type (reported as invalid params)."""
    def text(key: str, default: Optional[str] = "") -> Optional[str]:
        val = args.get(key, default)
        if not isinstance(val, str) and not (val is None and default is None):
            raise ValueError("%s must be a string" % key)
        return val
    if name == "recommend_package":
        return recommend_package(text("task_description"))
    if name == "get_snippet":
        return get_snippet(text("package"), text("framework", None))
    if name == "check_config":
        return check_config(text("code_or_config"))
    if name == "list_packages":
        return list_packages(text("category", None))
    return {"error": "Unknown tool: %s" % name}


def _dispatch(req: Dict[str, Any], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    req_id, method, params = req["id"], req.get("method"), req.get("params") or {}
    if not isinstance(params, dict):
        return _error(req_id, _ERR_PARAMS, "params must be an object")
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {"jsonrpc": "2.0", "id": req_id, "result": {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "pqblocks-mcp", "version": VERSION},
            "instructions": INSTRUCTIONS}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}
    if method == "tools/call":
        args = params.get("arguments", {})
        if not isinstance(args, dict):
            return _error(req_id, _ERR_PARAMS, "arguments must be an object")
        try:
            res = _call_tool(params.get("name"), args)
        except ValueError as exc:
            return _error(req_id, _ERR_PARAMS, str(exc))
        result = {"content": [{"type": "text", "text": json.dumps(res, indent=2)}],
                  "isError": isinstance(res, dict) and "error" in res}
        if isinstance(res, dict) and any(t["name"] == params.get("name") and "outputSchema" in t for t in tools):
            result["structuredContent"] = res
        return {"jsonrpc": "2.0", "id": req_id, "result": result}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    return _error(req_id, _ERR_METHOD, "Method not found")


def _respond(raw: bytes, tools: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """One input line in, one reply (or None for blank lines and notifications). Never raises."""
    line = raw.decode("utf-8", errors="replace").strip()
    if not line:
        return None
    try:
        req = json.loads(line)
    except (ValueError, RecursionError):
        return _error(None, _ERR_PARSE, "Parse error")
    if not isinstance(req, dict) or "id" in req and not isinstance(req["id"], (str, int)):
        return _error(None, _ERR_REQUEST, "Invalid request")
    if "id" not in req:                      # a notification: never answered
        return None
    try:
        return _dispatch(req, tools)
    except Exception:                        # a bug in one call must not take the server down
        logger.exception("internal error handling %r", req.get("method"))
        return _error(req["id"], _ERR_INTERNAL, "Internal error")


def _serve_stdio(tools: List[Dict[str, Any]]) -> None:
    stdin = sys.stdin.buffer
    while True:
        raw = stdin.readline(MAX_LINE_BYTES + 1)
        if not raw:
            return
        if len(raw) > MAX_LINE_BYTES and not raw.endswith(b"\n"):
            while raw and not raw.endswith(b"\n"):      # drop the rest of the oversized line
                raw = stdin.readline(MAX_LINE_BYTES)
            resp: Optional[Dict[str, Any]] = _error(None, _ERR_REQUEST, "Request too large")
        else:
            resp = _respond(raw, tools)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


def run_stdio_jsonrpc():
    """Fallback zero-dependency JSON-RPC stdio protocol handler."""
    logger.info("Running PQBlocks MCP server in stdio JSON-RPC mode")
    _serve_stdio(TOOLS)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", stream=sys.stderr)
    if _fastmcp_app is not None and "--stdio-fallback" not in sys.argv:
        _fastmcp_app.run()
    else:
        run_stdio_jsonrpc()


if __name__ == "__main__":
    main()
