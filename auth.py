from typing import Optional, Tuple

import bcrypt

from db import get_conn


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


def reset_password(email: str, new_password: str) -> Tuple[bool, str]:
    email = email.strip().lower()
    if not email:
        return False, "Email is required."
    if len(new_password) < 8:
        return False, "New password must be at least 8 characters."

    new_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET password_hash = %s WHERE email = %s",
                (new_hash, email),
            )
            if cur.rowcount == 0:
                return False, "No account found with that email."
    return True, "Password reset. Please log in with your new password."
