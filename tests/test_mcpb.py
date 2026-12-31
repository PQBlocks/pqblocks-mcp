"""Verify the exact artifact that an MCPB-enabled host would extract and run."""
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

from pqblocks_mcp import __version__

ROOT = Path(__file__).resolve().parents[1]


def _build(directory):
    # Use an isolated process and separate output paths so concurrent builds can't pass by accident.
    subprocess.run(
        [sys.executable, "-IS", "-c",
         "import runpy, sys, pathlib; runpy.run_path(sys.argv[1])['build'](pathlib.Path(sys.argv[2]))",
         str(ROOT / "scripts/build_mcpb.py"), str(directory)],
        cwd=directory.parent, check=True, timeout=20,
    )
    return directory / f"pqblocks-mcp-{__version__}.mcpb"


def test_bundle_contents_and_reproducibility(tmp_path):
    first = _build(tmp_path / "one")
    second = _build(tmp_path / "two")
    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert names == sorted({
            "manifest.json", "icon.png", "LICENSE", "NOTICE", "server/main.py",
            "server/pqblocks_mcp/__init__.py", "server/pqblocks_mcp/catalog.json",
            "server/pqblocks_mcp/catalog.py", "server/pqblocks_mcp/server.py",
            "server/pqblocks_mcp/tool_defs.py",
        })
        assert archive.read("server/pqblocks_mcp/catalog.json") == (
            ROOT / "src/pqblocks_mcp/catalog.json").read_bytes().replace(b"\r\n", b"\n")


def test_extracted_stdio(tmp_path):
    folder = tmp_path / "PQBlocks extension"
    with ZipFile(_build(tmp_path / "artifact")) as archive:
        archive.extractall(folder)
    manifest = json.loads((folder / "manifest.json").read_text())
    server = manifest["server"]
    assert server["type"] == "python"
    assert (folder / server["entry_point"]).is_file()
    config = server["mcp_config"]
    assert config["command"] == "python3"
    assert config["platform_overrides"]["win32"]["command"] == "python"
    args = [arg.replace("${__dirname}", str(folder)) for arg in config["args"]]
    assert "-I" in args and "-S" in args
    requests = [
        {"id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "smoke-test", "version": "1.0.0"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
        {"id": 3, "method": "tools/call", "params": {
            "name": "get_snippet", "arguments": {"package": "pqblocks-scan"}}},
        {"id": 4, "method": "tools/call", "params": {
            "name": "get_snippet", "arguments": {"package": "no-such-pqblocks-package"}}},
    ]
    wire = "".join(json.dumps({"jsonrpc": "2.0", **req}) + "\n" for req in requests)
    result = subprocess.run([sys.executable, *args], input=wire, cwd=tmp_path, text=True,
                            capture_output=True, check=True, timeout=20)
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    assert [row["id"] for row in replies] == [1, 2, 3, 4]
    hello, tools, found, missing = [row["result"] for row in replies]
    assert hello["serverInfo"]["version"] == manifest["version"] == __version__
    assert manifest["tools"] == [{"name": t["name"], "description": t["description"]} for t in tools["tools"]]
    assert found["isError"] is False
    assert json.loads(found["content"][0]["text"])["package"] == "pqblocks-scan"
    assert missing["isError"] is True
