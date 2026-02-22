"""
attachment_handler.py - Save email attachments to the local filesystem.
"""

import os
import re
from typing import Dict, Any, Optional
from email.message import Message


def sanitize_filename(name: str) -> str:
    """Remove characters that are unsafe in filenames."""
    name = re.sub(r'[\\/:*?"<>|]', "_", name)
    name = name.strip(". ")
    return name or "attachment"


def save_attachment(
    attachment: Dict[str, Any],
    dest_dir: str,
) -> tuple[bool, str]:
    """
    Save a single attachment dict (from email_parser) to *dest_dir*.

    Returns (success, path_or_error_message).
    """
    try:
        part: Message = attachment.get("part")
        if part is None:
            return False, "No part data in attachment"

        filename = sanitize_filename(attachment.get("filename", "attachment"))
        payload = part.get_payload(decode=True)
        if payload is None:
            return False, f"Could not decode payload for {filename}"

        os.makedirs(dest_dir, exist_ok=True)

        # Avoid overwriting existing files
        dest_path = os.path.join(dest_dir, filename)
        base, ext = os.path.splitext(filename)
        counter = 1
        while os.path.exists(dest_path):
            dest_path = os.path.join(dest_dir, f"{base}_{counter}{ext}")
            counter += 1

        with open(dest_path, "wb") as f:
            f.write(payload)

        return True, dest_path

    except Exception as e:
        return False, str(e)


def get_default_download_dir() -> str:
    """Return the user's Downloads folder (cross-platform)."""
    home = os.path.expanduser("~")
    downloads = os.path.join(home, "Downloads", "EmailClientAttachments")
    return downloads


def format_size(size_bytes: int) -> str:
    """Human-readable file size."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.1f} MB"
    else:
        return f"{size_bytes / (1024 ** 3):.1f} GB"


def get_file_icon(filename: str) -> str:
    """Return a simple text icon based on file extension."""
    ext = os.path.splitext(filename)[1].lower()
    icons = {
        ".pdf": "[PDF]",
        ".doc": "[DOC]", ".docx": "[DOC]",
        ".xls": "[XLS]", ".xlsx": "[XLS]",
        ".ppt": "[PPT]", ".pptx": "[PPT]",
        ".jpg": "[IMG]", ".jpeg": "[IMG]", ".png": "[IMG]",
        ".gif": "[IMG]", ".bmp": "[IMG]", ".svg": "[IMG]",
        ".zip": "[ZIP]", ".tar": "[ZIP]", ".gz": "[ZIP]",
        ".rar": "[ZIP]", ".7z": "[ZIP]",
        ".mp3": "[AUD]", ".wav": "[AUD]", ".flac": "[AUD]",
        ".mp4": "[VID]", ".avi": "[VID]", ".mov": "[VID]",
        ".py": "[PY]",  ".js": "[JS]",  ".html": "[HTM]",
        ".css": "[CSS]", ".txt": "[TXT]", ".csv": "[CSV]",
    }
    return icons.get(ext, "[FILE]")
