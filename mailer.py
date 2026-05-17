"""Email sending via Resend.

Reads RESEND_API_KEY and APP_BASE_URL from env. RESEND_FROM defaults to
Resend's shared sandbox sender (works without a verified domain).
"""

import os

import resend


def _api_key() -> str:
    key = os.environ.get("RESEND_API_KEY")
    if not key:
        raise RuntimeError("RESEND_API_KEY is not set")
    return key


def _from_address() -> str:
    return os.environ.get("RESEND_FROM", "onboarding@resend.dev")


def _base_url() -> str:
    base = os.environ.get("APP_BASE_URL", "http://localhost:8501")
    return base.rstrip("/")


def send_password_reset_email(to_email: str, token: str) -> None:
    resend.api_key = _api_key()
    link = f"{_base_url()}/?reset_token={token}"
    resend.Emails.send(
        {
            "from": _from_address(),
            "to": to_email,
            "subject": "Reset your Ask Roy password",
            "html": (
                f"<p>Click the link below to reset your password. "
                f"It expires in 30 minutes and can only be used once.</p>"
                f'<p><a href="{link}">Reset password</a></p>'
                f"<p>If you didn't request this, ignore this email.</p>"
            ),
        }
    )
