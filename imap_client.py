"""
imap_client.py - Fetch emails via Gmail IMAP over SSL on port 993.
"""

import imaplib
import ssl
import email as email_lib
from typing import List, Dict, Optional, Callable

import config
from email_parser import parse_email_message


class IMAPClient:
    """Handles connecting to Gmail IMAP and fetching emails."""

    def __init__(self):
        self.host = config.IMAP_HOST
        self.port = config.IMAP_PORT
        self.email_addr = config.EMAIL_ADDRESS
        self.password = config.EMAIL_PASSWORD
        self._connection: Optional[imaplib.IMAP4_SSL] = None

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def connect(self) -> tuple[bool, str]:
        """Open an IMAP SSL connection and log in."""
        try:
            context = ssl.create_default_context()
            self._connection = imaplib.IMAP4_SSL(
                self.host, self.port, ssl_context=context
            )
            self._connection.login(self.email_addr, self.password)
            return True, "Connected successfully"
        except imaplib.IMAP4.error as e:
            self._connection = None
            return False, f"IMAP error: {e}"
        except Exception as e:
            self._connection = None
            return False, f"Connection error: {e}"

    def disconnect(self):
        """Gracefully close the IMAP connection."""
        if self._connection:
            try:
                self._connection.logout()
            except Exception:
                pass
            self._connection = None

    def is_connected(self) -> bool:
        return self._connection is not None

    # ------------------------------------------------------------------
    # Fetch helpers
    # ------------------------------------------------------------------

    def _ensure_connected(self) -> tuple[bool, str]:
        if not self.is_connected():
            return self.connect()
        # Send a NOOP to verify connection is still alive
        try:
            self._connection.noop()
            return True, "Connected"
        except Exception:
            return self.connect()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fetch_inbox(
        self,
        limit: int = 20,
        progress_callback: Optional[Callable[[str], None]] = None,
    ) -> tuple[bool, str, List[Dict]]:
        """
        Fetch the latest *limit* messages from INBOX.

        Returns:
            (success, message, list_of_parsed_email_dicts)
        """
        def _notify(msg: str):
            if progress_callback:
                progress_callback(msg)

        _notify("Connecting to mail server...")
        ok, status = self._ensure_connected()
        if not ok:
            return False, status, []

        try:
            _notify("Selecting inbox...")
            rv, data = self._connection.select("INBOX", readonly=True)
            if rv != "OK":
                return False, f"Could not select INBOX: {data}", []

            total = int(data[0].decode())
            _notify(f"Found {total} messages. Fetching latest {limit}...")

            # Get the last `limit` message sequence numbers
            start = max(1, total - limit + 1)
            msg_ids = list(range(start, total + 1))
            msg_ids.reverse()  # newest first

            emails = []
            for idx, num in enumerate(msg_ids, 1):
                _notify(f"Fetching message {idx}/{len(msg_ids)}...")
                rv, msg_data = self._connection.fetch(str(num), "(RFC822)")
                if rv != "OK" or not msg_data or not msg_data[0]:
                    continue
                raw = msg_data[0][1]
                parsed = parse_email_message(raw, uid=str(num))
                if parsed:
                    emails.append(parsed)

            _notify(f"Loaded {len(emails)} emails.")
            return True, f"Loaded {len(emails)} emails.", emails

        except imaplib.IMAP4.error as e:
            return False, f"IMAP error: {e}", []
        except Exception as e:
            return False, f"Error fetching inbox: {e}", []

    def fetch_sent(
        self,
        limit: int = 20,
        progress_callback: Optional[Callable[[str], None]] = None,
    ) -> tuple[bool, str, List[Dict]]:
        """Fetch latest messages from the Sent folder."""
        def _notify(msg: str):
            if progress_callback:
                progress_callback(msg)

        _notify("Connecting to mail server...")
        ok, status = self._ensure_connected()
        if not ok:
            return False, status, []

        # Gmail sent folder names to try
        sent_folders = ['"[Gmail]/Sent Mail"', "[Gmail]/Sent Mail", "Sent"]

        for folder in sent_folders:
            try:
                rv, data = self._connection.select(folder, readonly=True)
                if rv == "OK":
                    break
            except Exception:
                continue
        else:
            return False, "Could not find Sent folder", []

        try:
            total = int(data[0].decode())
            _notify(f"Found {total} sent messages.")
            start = max(1, total - limit + 1)
            msg_ids = list(range(start, total + 1))
            msg_ids.reverse()

            emails = []
            for idx, num in enumerate(msg_ids, 1):
                _notify(f"Fetching sent {idx}/{len(msg_ids)}...")
                rv, msg_data = self._connection.fetch(str(num), "(RFC822)")
                if rv != "OK" or not msg_data or not msg_data[0]:
                    continue
                raw = msg_data[0][1]
                parsed = parse_email_message(raw, uid=str(num))
                if parsed:
                    emails.append(parsed)

            return True, f"Loaded {len(emails)} sent emails.", emails

        except Exception as e:
            return False, f"Error fetching sent: {e}", []

    def fetch_full_email(self, uid: str) -> tuple[bool, str, Optional[Dict]]:
        """Fetch a single email by sequence number (uid)."""
        ok, status = self._ensure_connected()
        if not ok:
            return False, status, None
        try:
            self._connection.select("INBOX", readonly=True)
            rv, msg_data = self._connection.fetch(uid, "(RFC822)")
            if rv != "OK" or not msg_data or not msg_data[0]:
                return False, "Could not fetch email", None
            raw = msg_data[0][1]
            parsed = parse_email_message(raw, uid=uid, full_body=True)
            return True, "OK", parsed
        except Exception as e:
            return False, str(e), None
