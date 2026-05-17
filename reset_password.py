"""Dev-only password reset.

Usage:
    python reset_password.py <email> <new_password>

Updates the bcrypt hash for the given user. Requires DATABASE_URL in env
(or .env). Not exposed in the app.
"""

import sys

import bcrypt

from db import get_conn


def main():
    if len(sys.argv) != 3:
        print("usage: python reset_password.py <email> <new_password>")
        sys.exit(2)

    email = sys.argv[1].strip().lower()
    password = sys.argv[2]

    if len(password) < 8:
        print("error: password must be at least 8 characters")
        sys.exit(1)

    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET password_hash = %s WHERE email = %s",
                (pw_hash, email),
            )
            if cur.rowcount == 0:
                print(f"error: no user found with email {email!r}")
                sys.exit(1)

    print(f"password reset for {email}")


if __name__ == "__main__":
    main()
