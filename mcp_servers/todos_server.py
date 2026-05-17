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


@mcp.tool()
def add_todo(title: str) -> dict:
    """Create a new todo for the user. Returns the created row."""
    title = (title or "").strip()
    if not title:
        return {"error": "title is required"}
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO todos (user_id, title) VALUES (%s, %s) "
                "RETURNING id, title, done, created_at",
                (_user_id(), title),
            )
            return _serialize(cur.fetchone())


@mcp.tool()
def set_todo_done(todo_id: int, done: bool = True) -> dict:
    """Mark a todo done (or undone). Returns {ok, todo_id, done} or an error."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE todos SET done = %s "
                "WHERE id = %s AND user_id = %s "
                "RETURNING id",
                (done, todo_id, _user_id()),
            )
            if cur.fetchone() is None:
                return {"error": f"todo {todo_id} not found"}
            return {"ok": True, "todo_id": todo_id, "done": done}


@mcp.tool()
def delete_todo(todo_id: int) -> dict:
    """Delete a todo. Returns {ok, todo_id} or an error."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM todos WHERE id = %s AND user_id = %s RETURNING id",
                (todo_id, _user_id()),
            )
            if cur.fetchone() is None:
                return {"error": f"todo {todo_id} not found"}
            return {"ok": True, "todo_id": todo_id}


if __name__ == "__main__":
    mcp.run()
