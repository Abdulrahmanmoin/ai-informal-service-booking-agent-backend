import smtplib
from app.core.logging import logger
from email.mime.text import MIMEText

from app.core.config import settings
from app.core.celery_app import celery_app


def send_email_smtp(to_email: str, subject: str, body_text: str):
    """
    Helper function to construct and send a plain-text email via Google SMTP.
    - Added timeout to prevent worker hangs.
    - Uses settings directly inside the function for better testability.
    - Simplified to plain-text only.
    """
    logger.info("email_attempt - email: %s, subject: %s", to_email, subject)
    
    # Construct a plain text message
    msg = MIMEText(body_text, "plain")
    msg["From"] = settings.SMTP_USER
    msg["To"] = to_email
    msg["Subject"] = subject

    try:
        # Use a 10-second timeout to prevent blocking the Celery worker indefinitely
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()  # Secure the connection
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        logger.info("email_success - email: %s", to_email)
    except Exception as e:
        logger.error("email_failed - email: %s, error: %s", to_email, str(e))
        raise


@celery_app.task(bind=True, max_retries=3, name="send_otp_email_task")
def send_otp_email(self, to_email: str, otp_code: str):
    text_content = (
        f"Welcome to Work!\n\n"
        f"Your 6-digit verification code is: {otp_code}\n\n"
        f"This code will expire in 10 minutes."
    )

    try:
        send_email_smtp(
            to_email=to_email,
            subject="Your Verification Code",
            body_text=text_content
        )
        logger.info("otp_email_sent - email: %s", to_email)
        return True
    except Exception as exc:
        logger.warning("otp_email_retry - email: %s, retry_count: %d, error: %s", to_email, self.request.retries, str(exc))
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(bind=True, max_retries=3, name="send_reset_password_email_task")
def send_reset_password_email(self, to_email: str, otp_code: str):
    text_content = (
        f"We received a request to reset your password.\n\n"
        f"Your 6-digit password reset code is: {otp_code}\n\n"
        f"This code will expire in 10 minutes. If you did not request this, please ignore this email."
    )

    try:
        send_email_smtp(
            to_email=to_email,
            subject="Password Reset Request",
            body_text=text_content
        )
        logger.info("password_reset_email_sent - email: %s", to_email)
        return True
    except Exception as exc:
        logger.warning("password_reset_email_retry - email: %s, retry_count: %d, error: %s", to_email, self.request.retries, str(exc))
        raise self.retry(exc=exc, countdown=60)
