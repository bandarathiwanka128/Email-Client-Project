"""
email_parser.py - Parse raw RFC 822 email bytes into structured dicts.
"""

import email as email_lib
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_to_datetime
from typing import Optional, Dict, List, Any
import datetime


def _decode_header_value(raw_value: str) -> str:
    """Decode an email header that may be encoded (RFC 2047)."""
    if not raw_value:
        return ""
    try:
        return str(make_header(decode_header(raw_value)))
    except Exception:
        return raw_value


def _get_body(msg: email_lib.message.Message) -> tuple[str, str]:
    """
    Extract the best available body from the message.
    Returns (plain_text, html_text).
    """
    plain = ""
    html = ""

    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", ""))
            # Skip attachments
            if "attachment" in disposition:
                continue
            if content_type == "text/plain" and not plain:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    plain = payload.decode(charset, errors="replace")
            elif content_type == "text/html" and not html:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    html = payload.decode(charset, errors="replace")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="replace")
            if msg.get_content_type() == "text/html":
                html = text
            else:
                plain = text

    return plain, html


def _get_attachments(msg: email_lib.message.Message) -> List[Dict[str, Any]]:
    """Return a list of attachment metadata dicts."""
    attachments = []
    for part in msg.walk():
        disposition = str(part.get("Content-Disposition", ""))
        if "attachment" in disposition:
            filename = part.get_filename()
            if filename:
                filename = _decode_header_value(filename)
            else:
                filename = "attachment"
            attachments.append(
                {
                    "filename": filename,
                    "content_type": part.get_content_type(),
                    "size": len(part.get_payload(decode=True) or b""),
                    "part": part,  # keep reference for download
                }
            )
    return attachments


def _format_date(date_str: Optional[str]) -> str:
    """Parse email date header into a readable string."""
    if not date_str:
        return "Unknown date"
    try:
        dt = parsedate_to_datetime(date_str)
        now = datetime.datetime.now(datetime.timezone.utc)
        delta = now - dt
        if delta.days == 0:
            return dt.strftime("Today %H:%M")
        elif delta.days == 1:
            return dt.strftime("Yesterday %H:%M")
        elif delta.days < 7:
            return dt.strftime("%A %H:%M")
        else:
            return dt.strftime("%b %d, %Y")
    except Exception:
        return date_str or "Unknown date"


def _format_date_full(date_str: Optional[str]) -> str:
    """Full date/time string for detail view."""
    if not date_str:
        return "Unknown date"
    try:
        dt = parsedate_to_datetime(date_str)
        return dt.strftime("%A, %B %d, %Y at %H:%M %Z")
    except Exception:
        return date_str or "Unknown date"


def parse_email_message(
    raw: bytes,
    uid: str = "",
    full_body: bool = False,
) -> Optional[Dict[str, Any]]:
    """
    Parse raw RFC 822 bytes into a structured dict.

    Keys returned:
        uid, subject, from_addr, from_name, to, date, date_full,
        date_raw, body_plain, body_html, body_preview,
        has_attachments, attachments
    """
    try:
        msg = email_lib.message_from_bytes(raw)

        subject = _decode_header_value(msg.get("Subject", "(No subject)"))
        from_raw = msg.get("From", "")
        from_name, from_addr = parseaddr(from_raw)
        from_name = _decode_header_value(from_name) or from_addr
        to_raw = msg.get("To", "")
        date_raw = msg.get("Date", "")

        plain, html = _get_body(msg)
        attachments = _get_attachments(msg)

        # Body preview (first 200 chars of plain text)
        preview_text = plain.strip() if plain else "(No preview available)"
        # Clean up whitespace
        preview_text = " ".join(preview_text.split())
        body_preview = preview_text[:200] + ("..." if len(preview_text) > 200 else "")

        return {
            "uid": uid,
            "subject": subject or "(No subject)",
            "from_addr": from_addr,
            "from_name": from_name or from_addr,
            "to": to_raw,
            "date": _format_date(date_raw),
            "date_full": _format_date_full(date_raw),
            "date_raw": date_raw,
            "body_plain": plain if full_body else "",
            "body_html": html if full_body else "",
            "body_preview": body_preview,
            "has_attachments": len(attachments) > 0,
            "attachments": attachments if full_body else [],
            "_raw_msg": msg,  # keep for later full-fetch
        }
    except Exception as e:
        print(f"[email_parser] Failed to parse email uid={uid}: {e}")
        return None
