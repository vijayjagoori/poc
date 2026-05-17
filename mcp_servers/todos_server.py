"""MCP server exposing todo data for the logged-in user.

Run as: python -m mcp_servers.todos_server
Reads MCP_USER_ID from env to scope all queries to one user.
DATABASE_URL must also be set.
"""

import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server.fastmcp import FastMCP

from db import get_conn

mcp = FastMCP("todos")


def _user_id() -> int:
    raw = os.environ.get("MCP_USER_ID")
    if not raw:
        raise RuntimeError("MCP_USER_ID is not set")
    return int(raw)


def _serialize(row: dict) -> dict:
    out = dict(row)
    for k, v in out.items():
        if isinstance(v, datetime):
            out[k] = v.isoformat()
    return out


@mcp.tool()
def list_todos(include_done: bool = True) -> list[dict]:
    """List the user's todos. Each todo has id, title, done, created_at."""
    sql = (
        "SELECT id, title, done, created_at FROM todos "
        "WHERE user_id = %s "
        + ("" if include_done else "AND done = FALSE ")
        + "ORDER BY done ASC, created_at DESC"
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (_user_id(),))
            return [_serialize(r) for r in cur.fetchall()]


@mcp.tool()
def todo_counts() -> dict:
    """Return counts: total, open, done."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT "
                "COUNT(*) AS total, "
                "COUNT(*) FILTER (WHERE done = FALSE) AS open, "
                "COUNT(*) FILTER (WHERE done = TRUE) AS done "
                "FROM todos WHERE user_id = %s",
                (_user_id(),),
            )
            row = cur.fetchone()
            return {k: int(v) for k, v in row.items()}


if __name__ == "__main__":
    mcp.run()
