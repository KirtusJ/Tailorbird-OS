"""An MCP server made with the official Python SDK (package mcp, 2.x), for tests/talk.py: nothing of the protocol in it was written here."""
import sys
try: from mcp.server.mcpserver import MCPServer as Server
except ImportError: from mcp.server.fastmcp import FastMCP as Server
s = Server('harbour')
@s.tool()
def add(a: int, b: int) -> int:
    """Adds two numbers"""
    return a + b
@s.tool()
def greet(name: str) -> str:
    """Says hello, in the language of the place"""
    return f'Moin, {name}!'
@s.tool()
def broken() -> str:
    """Always fails"""
    raise ValueError('the lamp is out')
if __name__ == '__main__':
    try: s.run(transport='streamable-http', host='0.0.0.0', port=int(sys.argv[1]))
    except TypeError: s.settings.host = '0.0.0.0'; s.settings.port = int(sys.argv[1]); s.run(transport='streamable-http')
