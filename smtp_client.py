"""
smtp_client.py - Send emails via Gmail SMTP using TLS on port 587.
"""

import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import os
from typing import List, Optional, Callable

import config


class SMTPClient:
    """Handles composing and sending emails through Gmail SMTP."""

    def __init__(self):
        self.host = config.SMTP_HOST
        self.port = config.SMTP_PORT
        self.email = config.EMAIL_ADDRESS
        self.password = config.EMAIL_PASSWORD

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        attachments: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[str], None]] = None,
    ) -> tuple[bool, str]:
        """
        Send an email with optional attachments.

        Args:
            to: Recipient email address (comma-separated for multiple).
            subject: Email subject line.
            body: Plain-text email body.
            attachments: List of absolute file paths to attach.
            progress_callback: Optional callable(message) for status updates.

        Returns:
            (success: bool, message: str)
        """
        def _notify(msg: str):
            if progress_callback:
                progress_callback(msg)

        try:
            _notify("Building message...")
            msg = MIMEMultipart()
            msg["From"] = self.email
            msg["To"] = to
            msg["Subject"] = subject

            # Attach body
            msg.attach(MIMEText(body, "plain", "utf-8"))

            # Attach files
            if attachments:
                for filepath in attachments:
                    if not os.path.isfile(filepath):
                        _notify(f"Warning: attachment not found: {filepath}")
                        continue
                    _notify(f"Attaching {os.path.basename(filepath)}...")
                    with open(filepath, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f'attachment; filename="{os.path.basename(filepath)}"',
                    )
                    msg.attach(part)

            _notify("Connecting to SMTP server...")
            context = ssl.create_default_context()

            with smtplib.SMTP(self.host, self.port, timeout=30) as server:
                _notify("Starting TLS encryption...")
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()

                _notify("Authenticating...")
                server.login(self.email, self.password)

                _notify("Sending email...")
                recipients = [r.strip() for r in to.split(",") if r.strip()]
                server.sendmail(self.email, recipients, msg.as_string())

            _notify("Email sent successfully!")
            return True, "Email sent successfully!"

        except smtplib.SMTPAuthenticationError:
            msg = "Authentication failed. Check your email and app password in .env"
            _notify(msg)
            return False, msg
        except smtplib.SMTPRecipientsRefused as e:
            msg = f"Recipient refused: {e}"
            _notify(msg)
            return False, msg
        except smtplib.SMTPException as e:
            msg = f"SMTP error: {e}"
            _notify(msg)
            return False, msg
        except TimeoutError:
            msg = "Connection timed out. Check your internet connection."
            _notify(msg)
            return False, msg
        except Exception as e:
            msg = f"Unexpected error: {e}"
            _notify(msg)
            return False, msg
