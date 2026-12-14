"""Tool definitions are what agents and Glama read: complete, honest, and in step with the code."""

import asyncio
import functools
import json
import subprocess
import sys

import pytest

from pqblocks_mcp import catalog

HINTS = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
WITH_OUTPUT_SCHEMA = {"recommend_package", "get_snippet", "check_config"}


def _rpc(*msgs):
    raw = ("\n".join(json.dumps(m) for m in msgs) + "\n").encode()
    out = subprocess.run([sys.executable, "-I", "-m", "pqblocks_mcp.server", "--stdio-fallback"],
                         input=raw, capture_output=True, timeout=60).stdout.decode().splitlines()
    return {r["id"]: r for r in map(json.loads, out)}


@functools.lru_cache(maxsize=None)
def _tools():
    return _rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})[1]["result"]["tools"]


def _call(name, arguments):
    return _rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": name, "arguments": arguments}})[1]["result"]


def test_every_tool_is_fully_described():
    tools = _tools()
    assert {t["name"] for t in tools} == {"recommend_package", "get_snippet", "check_config", "list_packages"}
    for t in tools:
        assert t["title"] and len(t["description"]) > 200, t["name"]
        assert t["annotations"] == {**HINTS, "title": t["title"]}, t["name"]
        schema = t["inputSchema"]
        assert schema["additionalProperties"] is False
        assert schema["properties"], t["name"]
        for pname, prop in schema["properties"].items():
            assert prop.get("description") and prop.get("examples"), (t["name"], pname)
        assert ("outputSchema" in t) == (t["name"] in WITH_OUTPUT_SCHEMA), t["name"]


def test_descriptions_name_their_sibling_tools_and_limits():
    by = {t["name"]: t["description"] for t in _tools()}
    assert "get_snippet" in by["recommend_package"] and "list_packages" in by["recommend_package"]
    assert "recommend_package" in by["get_snippet"]
    assert f"{catalog._MAX_INPUT_CHARS:,}" in by["check_config"] and str(catalog._MAX_FINDINGS) in by["check_config"]
    assert "not a security or compliance verdict" in by["check_config"]


CASES = [
    ("recommend_package", {"task_description": "sign JWTs with ML-DSA"}),
    ("recommend_package", {"task_description": "zzzz qqqq"}),
    ("get_snippet", {"package": "pqblocks-jose"}),
    ("get_snippet", {"package": "scan", "framework": "fastapi"}),
    ("get_snippet", {"package": "no-such-package"}),
    ("check_config", {"code_or_config": 'alg = "RS256"\nh = hashlib.md5(x)'}),
    ("check_config", {"code_or_config": "x = 1"}),
    ("check_config", {"code_or_config": "a" * (catalog._MAX_INPUT_CHARS + 1)}),
]


@pytest.mark.parametrize("name,args", CASES)
def test_structured_content_matches_text_and_is_declared_in_the_output_schema(name, args):
    declared = next(t for t in _tools() if t["name"] == name)["outputSchema"]["properties"]
    res = _call(name, args)
    assert res["structuredContent"] == json.loads(res["content"][0]["text"])
    assert set(res["structuredContent"]) <= set(declared), set(res["structuredContent"]) - set(declared)


def test_list_packages_keeps_its_array_output_without_structured_content():
    res = _call("list_packages", {})
    assert isinstance(json.loads(res["content"][0]["text"]), list) and "structuredContent" not in res


def test_initialize_carries_server_instructions_naming_every_tool():
    text = _rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})[1]["result"]["instructions"]
    assert all(n in text for n in ("recommend_package", "get_snippet", "check_config", "list_packages"))


def test_sdk_path_advertises_the_same_titles_annotations_and_parameter_docs():
    pytest.importorskip("mcp.server.fastmcp")
    from pqblocks_mcp import server
    listed = asyncio.run(server._fastmcp_app.list_tools())
    assert {t.name for t in listed} == {"recommend_package", "get_snippet", "check_config", "list_packages"}
    for t in listed:
        assert t.title and t.annotations.readOnlyHint is True and t.annotations.openWorldHint is False
        assert all(p.get("description") for p in t.inputSchema["properties"].values()), t.name
