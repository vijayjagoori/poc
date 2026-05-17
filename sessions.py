"""Server-side session store: cookie token <-> users row.

Cookie holds a random opaque token. The DB only stores its sha256 hash, so
a leaked DB doesn't grant valid sessions. Sessions are revocable and have
a 30-day TTL.
"""

import secrets
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Optional

from db import get_conn

SESSION_TTL_DAYS = 30
COOKIE_NAME = "ask_roy_session"


def _hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def create_session(user_id: int) -> tuple[str, datetime]:
    """Create a session row and return (raw_token, expires_at)."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_TTL_DAYS)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO sessions (user_id, token_hash, expires_at) "
                "VALUES (%s, %s, %s)",
                (user_id, _hash_token(token), expires_at),
            )
    return token, expires_at


def resolve_session(token: Optional[str]) -> Optional[dict]:
    """Return {'user_id', 'email'} for a valid token, or None."""
    if not token:
        return None
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT s.user_id, s.expires_at, s.revoked_at, u.email "
                "FROM sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = %s",
                (_hash_token(token),),
            )
            row = cur.fetchone()
    if not row:
        return None
    if row["revoked_at"] is not None:
        return None
    if row["expires_at"] < datetime.now(timezone.utc):
        return None
    return {"user_id": row["user_id"], "email": row["email"]}


def revoke_session(token: Optional[str]) -> None:
    if not token:
        return
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE sessions SET revoked_at = NOW() "
                "WHERE token_hash = %s AND revoked_at IS NULL",
                (_hash_token(token),),
            )
