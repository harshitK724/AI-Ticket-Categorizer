"""MCP stdio entry. mcp 2.x exposes MCPServer (formerly FastMCP)."""

from app.mcp_server.server import mcp

__all__ = ["mcp"]
