import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def send_task_assignment_email(
    *,
    recipient: str,
    task_title: str,
) -> None:
    settings = get_settings()
    if not settings.smtp_host or not settings.email_from:
        logger.info(
            "Assignment email skipped because SMTP is not configured: %s",
            recipient,
        )
        return

    message = EmailMessage()
    message["Subject"] = f"You were assigned to: {task_title}"
    message["From"] = settings.email_from
    message["To"] = recipient
    message.set_content(f'You have been assigned to the TaskHub task "{task_title}".')

    with smtplib.SMTP(
        settings.smtp_host,
        settings.smtp_port,
        timeout=10,
    ) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_username and settings.smtp_password:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)
