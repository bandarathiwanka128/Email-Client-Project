"""
config.py - Load environment variables and provide app configuration.
"""

import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Email credentials
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
APP_NAME = os.getenv("APP_NAME", "Email Client")

# SMTP configuration
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

# IMAP configuration
IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993

# UI configuration
INBOX_FETCH_LIMIT = 20

# Theme colors
THEME = {
    "bg_dark":       "#1e1e2e",
    "bg_medium":     "#2a2a3e",
    "bg_light":      "#313244",
    "accent":        "#89b4fa",
    "accent_hover":  "#74c7ec",
    "text_primary":  "#cdd6f4",
    "text_secondary":"#a6adc8",
    "text_muted":    "#6c7086",
    "success":       "#a6e3a1",
    "error":         "#f38ba8",
    "warning":       "#fab387",
    "border":        "#45475a",
    "selected":      "#313244",
}

# Font configuration
FONTS = {
    "default":   ("Segoe UI", 10),
    "small":     ("Segoe UI", 9),
    "large":     ("Segoe UI", 12),
    "title":     ("Segoe UI", 14, "bold"),
    "heading":   ("Segoe UI", 11, "bold"),
    "mono":      ("Consolas", 10),
}


def validate_config() -> tuple[bool, str]:
    """Return (ok, message) indicating whether credentials are set."""
    if not EMAIL_ADDRESS:
        return False, "EMAIL_ADDRESS is not set in .env"
    if not EMAIL_PASSWORD:
        return False, "EMAIL_PASSWORD is not set in .env"
    return True, "Configuration loaded successfully"
