"""Start the bundled server without loading user site packages or the optional SDK."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pqblocks_mcp.server import run_stdio_jsonrpc

if __name__ == "__main__":
    run_stdio_jsonrpc()
