"""Minimal SMTP delivery for one-time authentication codes."""
import smtplib
from email.message import EmailMessage
from .config import settings


def send_verification_code(recipient: str, code: str, purpose: str) -> None:
    if not settings.smtp_host or not settings.smtp_from_email:
        if settings.app_env.lower() == "production":
            raise RuntimeError("Email delivery is not configured. Set SMTP environment variables.")
        return
    message = EmailMessage()
    message["Subject"] = "Your ResolveIQ AI verification code"
    message["From"] = settings.smtp_from_email
    message["To"] = recipient
    action = ("complete your registration" if purpose == "registration" else "reset your password" if purpose == "password_reset" else "finish signing in")
    message.set_content(
        f"Use this code to {action}: {code}\n\n"
        "This code expires in 10 minutes. If you did not request it, ignore this email."
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(message)
