"""Build the standalone desktop bundle with Python's standard library."""
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pqblocks_mcp import __version__
from pqblocks_mcp.server import VERSION
from pqblocks_mcp.tool_defs import TOOLS

REPOSITORY = "https://github.com/PQBlocks/pqblocks-mcp"
ENTRY = "server/main.py"
PACKAGE_FILES = ("__init__.py", "catalog.py", "catalog.json", "server.py", "tool_defs.py")


def manifest():
    return {
        "manifest_version": "0.4",
        "name": "pqblocks-mcp",
        "display_name": "PQBlocks (Post Quantum Blocks)",
        "version": __version__,
        "description": "Find post-quantum libraries, look up quickstarts and explore quantum-inspired optimization packages.",
        "author": {"name": "PQBlocks", "url": "https://pqblocks.org/"},
        "repository": {"type": "git", "url": REPOSITORY},
        "homepage": "https://pqblocks.org/",
        "documentation": "https://docs.pqblocks.org/ai/mcp/",
        "support": REPOSITORY + "/issues",
        "icon": "icon.png",
        "license": "Apache-2.0",
        "compatibility": {"runtimes": {"python": ">=3.10.0 <4"}},
        "server": {
            "type": "python",
            "entry_point": ENTRY,
            "mcp_config": {
                "command": "python3",
                "args": ["-I", "-S", "-B", "-u", "${__dirname}/" + ENTRY],
                "platform_overrides": {"win32": {"command": "python"}},
            },
        },
        "tools": [{"name": tool["name"], "description": tool["description"]} for tool in TOOLS],
    }


def build(output_dir):
    if VERSION != __version__:
        raise ValueError("MCP handshake and package versions disagree")
    entries = {
        "manifest.json": (json.dumps(manifest(), indent=2, sort_keys=True) + "\n").encode(),
        ENTRY: (ROOT / "mcpb/main.py").read_bytes(),
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "NOTICE": (ROOT / "NOTICE").read_bytes(),
        "icon.png": (ROOT / "assets/pqblocks-logo-400.png").read_bytes(),
    }
    for name in PACKAGE_FILES:
        entries["server/pqblocks_mcp/" + name] = (ROOT / "src/pqblocks_mcp" / name).read_bytes()
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"pqblocks-mcp-{__version__}.mcpb"
    # Fixed paths, permissions, timestamps and no zlib dependency for stable release hashes.
    with ZipFile(target, "w", compression=ZIP_STORED) as archive:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data if name.endswith(".png") else data.replace(b"\r\n", b"\n"))
    return target


if __name__ == "__main__":
    path = build(ROOT / "dist")
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
