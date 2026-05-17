"""Bridge between MCP servers (stdio) and OpenAI tool-calling.

Spawns one or more MCP servers as subprocesses, lists their tools, and
exposes them as OpenAI tool definitions. Routes OpenAI tool calls back to
the right MCP server.
"""

import asyncio
import json
import os
import sys
from contextlib import AsyncExitStack
from dataclasses import dataclass
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@dataclass
class ServerSpec:
    name: str
    command: str
    args: list[str]
    env: dict[str, str]


class MCPBridge:
    def __init__(self, servers: list[ServerSpec]):
        self._servers = servers
        self._stack: AsyncExitStack | None = None
        self._sessions: dict[str, ClientSession] = {}
        self._tool_to_server: dict[str, str] = {}
        self._openai_tools: list[dict] = []

    async def __aenter__(self):
        self._stack = AsyncExitStack()
        await self._stack.__aenter__()
        for spec in self._servers:
            params = StdioServerParameters(
                command=spec.command,
                args=spec.args,
                env={**os.environ, **spec.env},
            )
            read, write = await self._stack.enter_async_context(stdio_client(params))
            session = await self._stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            self._sessions[spec.name] = session

            tools = await session.list_tools()
            for t in tools.tools:
                self._tool_to_server[t.name] = spec.name
                self._openai_tools.append(
                    {
                        "type": "function",
                        "function": {
                            "name": t.name,
                            "description": t.description or "",
                            "parameters": t.inputSchema
                            or {"type": "object", "properties": {}},
                        },
                    }
                )
        return self

    async def __aexit__(self, exc_type, exc, tb):
        if self._stack is not None:
            await self._stack.__aexit__(exc_type, exc, tb)

    @property
    def openai_tools(self) -> list[dict]:
        return self._openai_tools

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        server_name = self._tool_to_server.get(name)
        if server_name is None:
            return json.dumps({"error": f"unknown tool: {name}"})
        session = self._sessions[server_name]
        result = await session.call_tool(name, arguments)
        parts: list[str] = []
        for c in result.content:
            text = getattr(c, "text", None)
            if text is not None:
                parts.append(text)
        return "\n".join(parts) if parts else json.dumps({"ok": True})


def todos_server_spec(user_id: int) -> ServerSpec:
    return ServerSpec(
        name="todos",
        command=sys.executable,
        args=["-m", "mcp_servers.todos_server"],
        env={"MCP_USER_ID": str(user_id)},
    )


def run_async(coro):
    """Run an async coroutine from sync Streamlit code."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            raise RuntimeError("loop already running")
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)
