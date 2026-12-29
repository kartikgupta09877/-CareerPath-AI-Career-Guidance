import asyncio
import logging
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage

from app.core.config import settings
from app.core.database import db

logger = logging.getLogger(__name__)


def _is_due(value: str | None) -> bool:
    if not value:
        return False
    try:
        due = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        return due <= datetime.now(timezone.utc)
    except ValueError:
        try:
            return datetime.fromisoformat(value).date() <= datetime.now().date()
        except ValueError:
            return False


def _send_email(recipient: str, subject: str, body: str) -> None:
    if not all([settings.SMTP_HOST, settings.SMTP_FROM_EMAIL]):
        raise RuntimeError("SMTP is not configured")
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()
        if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(message)


async def dispatch_due_reminders() -> int:
    """Deliver only due, opted-in reminder emails; each notification is sent once."""
    notifications = await db.find_many("notifications", {"type": "follow_up"}, sort_key="scheduled_for", reverse=False, limit=1000)
    sent = 0
    for notification in notifications:
        if notification.get("email_sent_at") or not _is_due(notification.get("scheduled_for")):
            continue
        profile = await db.find_one("user_profiles", {"user_id": notification["user_id"]})
        user = await db.find_one("users", {"id": notification["user_id"]})
        if not profile or not profile.get("email_notifications") or not user or not user.get("email"):
            continue
        try:
            await asyncio.to_thread(_send_email, user["email"], notification["title"], notification["message"])
            await db.update_one("notifications", {"id": notification["id"], "user_id": notification["user_id"]}, {"email_sent_at": datetime.utcnow().isoformat()})
            sent += 1
        except Exception as exc:
            logger.warning("Reminder email not sent for %s: %s", notification["id"], exc)
    return sent
