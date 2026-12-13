"""Verify the real local stdio adapter against a running JoeFX research app.

Run with the interpreter where requirements-mcp.txt is installed. Makes no POSTs.
"""
import sys
from pathlib import Path

import anyio
from mcp import Client
from mcp.client.stdio import StdioServerParameters


async def main():
    root = Path(__file__).resolve().parent.parent
    params = StdioServerParameters(command=sys.executable,
                                   args=['-m', 'joefx.mcp_server'], cwd=str(root))
    async with Client(params) as client:
        tools = (await client.list_tools()).tools
        expected = {'joefx_market_context', 'joefx_readiness',
                    'joefx_news_context', 'joefx_research_results'}
        if {tool.name for tool in tools} != expected:
            raise RuntimeError('Unexpected tool inventory.')
        for name in sorted(expected):
            result = await client.call_tool(name, {})
            if result.is_error:
                raise RuntimeError(f'{name} failed. Start JoeFX locally and retry.')
            print(f'{name}: passed (stdio protocol and loopback API)')


if __name__ == '__main__':
    anyio.run(main)
