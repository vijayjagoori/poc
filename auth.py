import secrets
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Optional, Tuple

import bcrypt

from db import get_conn
from mailer import send_password_reset_email

RESET_TOKEN_TTL_MINUTES = 30


def _hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def signup(email: str, password: str) -> Tuple[bool, str]:
    email = email.strip().lower()
    if not email or not password:
        return False, "Email and password are required."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."

    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                return False, "An account with that email already exists."
            cur.execute(
                "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
                (email, pw_hash),
            )
    return True, "Account created. Please log in."


def login(email: str, password: str) -> Tuple[bool, str, Optional[int]]:
    email = email.strip().lower()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, password_hash FROM users WHERE email = %s", (email,)
            )
            row = cur.fetchone()

    if not row:
        return False, "Invalid email or password.", None
    if not bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
        return False, "Invalid email or password.", None
    return True, "Logged in.", row["id"]


def change_password(
    user_id: int, current_password: str, new_password: str
) -> Tuple[bool, str]:
    if len(new_password) < 8:
        return False, "New password must be at least 8 characters."

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT password_hash FROM users WHERE id = %s", (user_id,)
            )
            row = cur.fetchone()
            if not row:
                return False, "User not found."
            if not bcrypt.checkpw(
                current_password.encode(), row["password_hash"].encode()
            ):
                return False, "Current password is incorrect."

            new_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
            cur.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (new_hash, user_id),
            )
    return True, "Password updated."


def request_password_reset(email: str) -> Tuple[bool, str]:
    """Generate a reset token and email it. Always returns the same generic
    message to avoid leaking which emails exist."""
    generic = (
        "If an account exists for that email, a reset link has been sent. "
        "Check your inbox (and spam folder)."
    )
    email = email.strip().lower()
    if not email:
        return False, "Email is required."

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE email = %s", (email,))
            row = cur.fetchone()

            if row:
                token = secrets.token_urlsafe(32)
                token_hash = _hash_token(token)
                expires_at = datetime.now(timezone.utc) + timedelta(
                    minutes=RESET_TOKEN_TTL_MINUTES
                )
                cur.execute(
                    "INSERT INTO password_reset_tokens "
                    "(user_id, token_hash, expires_at) VALUES (%s, %s, %s)",
                    (row["id"], token_hash, expires_at),
                )
                try:
                    send_password_reset_email(email, token)
                except Exception as e:
                    return False, f"Could not send email: {e}"

    return True, generic


def complete_password_reset(token: str, new_password: str) -> Tuple[bool, str]:
    if not token:
        return False, "Reset token is required."
    if len(new_password) < 8:
        return False, "New password must be at least 8 characters."

    token_hash = _hash_token(token)
    new_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, user_id, expires_at, used_at "
                "FROM password_reset_tokens WHERE token_hash = %s",
                (token_hash,),
            )
            row = cur.fetchone()
            if not row:
                return False, "Invalid reset link."
            if row["used_at"] is not None:
                return False, "This reset link has already been used."
            if row["expires_at"] < datetime.now(timezone.utc):
                return False, "This reset link has expired."

            cur.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (new_hash, row["user_id"]),
            )
            cur.execute(
                "UPDATE password_reset_tokens SET used_at = NOW() WHERE id = %s",
                (row["id"],),
            )

    return True, "Password reset. Please log in with your new password."
