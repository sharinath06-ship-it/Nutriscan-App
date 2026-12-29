"""
Gmail SMTP email service for NutriScan.
Used to send OTP codes for password reset.

Configuration (in .env file):
    GMAIL_USER=your@gmail.com
    GMAIL_APP_PASSWORD=your_16_digit_app_password
"""
import os
import smtplib
import socket
import ssl
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
load_dotenv()

GMAIL_USER = os.getenv("GMAIL_USER", "").strip()
# Google sometimes displays app passwords in groups separated by spaces.
# Gmail expects the password without those display spaces.
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "").strip().replace(" ", "")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

# If Python's DNS resolver temporarily fails inside Streamlit, connect to a
# known Gmail SMTP address while retaining smtp.gmail.com as the TLS hostname.
# The certificate therefore remains fully validated for Gmail.
_KNOWN_GMAIL_SMTP_IPS = (
    "192.178.211.109",
    "74.125.24.26",
    "74.125.26.26",
    "74.125.200.26",
)


class _SMTPWithFixedAddress(smtplib.SMTP):
    """SMTP client that connects to an IP while keeping the TLS hostname."""

    def __init__(self, host, port, fixed_address, timeout=30):
        self._fixed_address = fixed_address
        super().__init__(host, port, timeout=timeout)

    def _get_socket(self, host, port, timeout):
        return socket.create_connection(
            (self._fixed_address, port),
            timeout,
            self.source_address,
        )


def _resolve_smtp_addresses():
    """Resolve SMTP addresses, returning an empty list on DNS failure."""
    try:
        records = socket.getaddrinfo(
            SMTP_HOST,
            SMTP_PORT,
            type=socket.SOCK_STREAM,
        )
        addresses = []
        for record in records:
            address = record[4][0]
            if address not in addresses:
                addresses.append(address)
        return addresses
    except OSError:
        return []


def _smtp_targets():
    """Return normal-DNS and direct-IP connection targets in priority order."""
    configured = [
        item.strip()
        for item in os.getenv("SMTP_FALLBACK_IPS", "").split(",")
        if item.strip()
    ]
    addresses = configured + _resolve_smtp_addresses() + list(_KNOWN_GMAIL_SMTP_IPS)

    unique = []
    for address in addresses:
        if address not in unique:
            unique.append(address)

    # None means use normal DNS. IP targets are used only if DNS fails.
    return [None] + unique


def is_configured():
    """Check if Gmail SMTP is properly configured."""
    return bool(GMAIL_USER) and bool(GMAIL_APP_PASSWORD)


def send_otp_email(to_email, otp_code, user_name=""):
    """
    Send a password reset OTP email via Gmail SMTP.

    Args:
        to_email: Recipient email address
        otp_code: The 6-digit OTP code
        user_name: Optional user name for personalization

    Returns:
        (success: bool, message: str)
    """
    if not is_configured():
        return False, (
            "Gmail is not configured. Set GMAIL_USER and "
            "GMAIL_APP_PASSWORD in .env"
        )

    greeting = f"Hi {user_name}," if user_name else "Hi,"

    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #2e7d32;">🥗 NutriScan Password Reset</h2>
        <p>{greeting}</p>
        <p>We received a request to reset your NutriScan account password.</p>
        <p>Your verification code is:</p>
        <div style="background: #f5f5f5; padding: 20px; text-align: center; border-radius: 8px; margin: 20px 0;">
            <span style="font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #1a1a1a;">{otp_code}</span>
        </div>
        <p>This code will expire in <strong>10 minutes</strong>.</p>
        <p>If you did not request a password reset, you can safely ignore this email.</p>
        <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
        <p style="color: #888; font-size: 12px;">This is an automated message from NutriScan. Please do not reply.</p>
    </div>
    """

    text_content = (
        f"{greeting}\n\n"
        f"Your NutriScan password reset code is: {otp_code}\n"
        "This code will expire in 10 minutes.\n"
    )

    message = MIMEMultipart("alternative")
    message["Subject"] = "NutriScan - Password Reset OTP"
    message["From"] = GMAIL_USER
    message["To"] = to_email
    message.attach(MIMEText(text_content, "plain"))
    message.attach(MIMEText(html_content, "html"))

    context = ssl.create_default_context()
    last_error = None

    # DNS and home-network connections can fail briefly. Retry transient
    # network errors instead of immediately rejecting the user's reset flow.
    for attempt in range(3):
        try:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
                server.sendmail(GMAIL_USER, [to_email], message.as_string())

            return True, "OTP email sent successfully."

        except smtplib.SMTPAuthenticationError:
            return False, (
                "Gmail login failed. The app password is wrong or "
                "2-Step Verification is not enabled."
            )
        except (OSError, smtplib.SMTPException) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
        except Exception as exc:
            return False, f"Failed to send email: {str(exc)}"

    return False, (
        f"Failed to send email after 3 attempts: {last_error}. "
        "Check your internet connection/DNS and ensure "
        f"{SMTP_HOST}:{SMTP_PORT} is reachable, then try again."
    )
