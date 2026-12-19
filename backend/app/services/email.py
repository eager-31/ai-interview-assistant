import logging

import httpx

from app.core.config import settings
from app.core.retry import call_with_retries

logger = logging.getLogger(__name__)

# Brevo is called over HTTPS because free hosting plans often block outgoing SMTP ports.
BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def is_configured() -> bool:
    return bool(settings.brevo_api_key and settings.email_from)


async def send_password_reset(http: httpx.AsyncClient, to: str, link: str, minutes: int) -> None:
    """Runs after the response has been sent, so a failure can only be logged, not shown to the user."""

    async def send():
        response = await http.post(
            BREVO_URL,
            headers={"api-key": settings.brevo_api_key},
            json={
                "sender": {"name": "AI Interview Assistant", "email": settings.email_from},
                "to": [{"email": to}],
                "subject": "Reset your password",
                "textContent": (
                    "Someone asked to reset the password for your AI Interview Assistant account.\n\n"
                    f"Choose a new password here (the link works once, for {minutes} minutes):\n{link}\n\n"
                    "If this wasn't you, ignore this email. Your password has not changed."
                ),
            },
        )
        response.raise_for_status()

    try:
        await call_with_retries(send)
    except httpx.HTTPError as exc:
        status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
        logger.error("password reset email failed", extra={"upstream_status": status, "exception_type": type(exc).__name__})
