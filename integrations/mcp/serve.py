"""Portable entry point for MCP clients, independent of their working directory."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from joefx.mcp_server import mcp  # noqa: E402

if __name__ == '__main__':
    mcp.run()
