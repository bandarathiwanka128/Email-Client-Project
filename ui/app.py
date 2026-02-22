"""
ui/app.py - Main application window. Orchestrates all views.
"""

import tkinter as tk
from tkinter import messagebox
import threading
from typing import Dict, Any, Optional, List

import config
from config import THEME, FONTS
from smtp_client import SMTPClient
from imap_client import IMAPClient
from email_parser import parse_email_message

from ui.sidebar import Sidebar
from ui.inbox_view import InboxView
from ui.compose_view import ComposeView
from ui.email_view import EmailView


class SettingsView(tk.Frame):
    """Simple settings panel."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=THEME["bg_dark"], **kwargs)
        self._build()

    def _build(self):
        header = tk.Frame(self, bg=THEME["bg_medium"])
        header.pack(fill="x")
        tk.Label(
            header,
            text="Settings",
            font=FONTS["title"],
            bg=THEME["bg_medium"],
            fg=THEME["text_primary"],
        ).pack(side="left", padx=20, pady=14)

        content = tk.Frame(self, bg=THEME["bg_dark"])
        content.pack(fill="both", expand=True, padx=30, pady=30)

        sections = [
            ("Account", [
                ("Email Address", config.EMAIL_ADDRESS),
                ("SMTP Server", f"{config.SMTP_HOST}:{config.SMTP_PORT}"),
                ("IMAP Server", f"{config.IMAP_HOST}:{config.IMAP_PORT}"),
            ]),
            ("Preferences", [
                ("Emails to fetch", str(config.INBOX_FETCH_LIMIT)),
                ("Theme", "Dark (Catppuccin-inspired)"),
            ]),
        ]

        for section_title, items in sections:
            # Section header
            tk.Label(
                content,
                text=section_title,
                font=FONTS["heading"],
                bg=THEME["bg_dark"],
                fg=THEME["accent"],
            ).pack(anchor="w", pady=(16, 6))

            card = tk.Frame(content, bg=THEME["bg_medium"], padx=16, pady=12)
            card.pack(fill="x")

            for label, value in items:
                row = tk.Frame(card, bg=THEME["bg_medium"])
                row.pack(fill="x", pady=4)

                tk.Label(
                    row,
                    text=label + ":",
                    font=FONTS["default"],
                    bg=THEME["bg_medium"],
                    fg=THEME["text_muted"],
                    width=18,
                    anchor="w",
                ).pack(side="left")

                tk.Label(
                    row,
                    text=value,
                    font=FONTS["default"],
                    bg=THEME["bg_medium"],
                    fg=THEME["text_primary"],
                    anchor="w",
                ).pack(side="left")

        # Credentials note
        note = tk.Label(
            content,
            text="To change credentials, edit the .env file and restart the application.",
            font=FONTS["small"],
            bg=THEME["bg_dark"],
            fg=THEME["text_muted"],
            wraplength=500,
            justify="left",
        )
        note.pack(anchor="w", pady=(20, 0))


class SentView(tk.Frame):
    """Sent emails view - reuses InboxView-style layout."""

    def __init__(self, parent, on_select, **kwargs):
        super().__init__(parent, bg=THEME["bg_dark"], **kwargs)
        self.on_select = on_select
        self._build()

    def _build(self):
        # Reuse InboxView but relabelled
        self._inbox_view = InboxView(self, on_select=self.on_select)
        self._inbox_view.pack(fill="both", expand=True)
        # Override the header label
        # (InboxView header is internal - we change it via populate/show_loading)

    def get_inbox_view(self) -> InboxView:
        return self._inbox_view


class EmailApp(tk.Tk):
    """Root application window."""

    def __init__(self):
        super().__init__()

        self.title("Email Client")
        self.geometry("1100x700")
        self.minsize(800, 550)
        self.configure(bg=THEME["bg_dark"])

        # Clients
        self._smtp = SMTPClient()
        self._imap = IMAPClient()

        # State
        self._current_section = "inbox"
        self._inbox_emails: List[Dict] = []
        self._sent_emails: List[Dict] = []

        self._build_ui()
        self._apply_style()

        # Validate config on startup
        ok, msg = config.validate_config()
        if not ok:
            messagebox.showerror("Configuration Error", msg)
        else:
            self._set_status(f"Connected as {config.EMAIL_ADDRESS}", THEME["success"])

    def _build_ui(self):
        # Root layout: sidebar | main content
        root_frame = tk.Frame(self, bg=THEME["bg_dark"])
        root_frame.pack(fill="both", expand=True)

        # Sidebar
        self._sidebar = Sidebar(root_frame, on_navigate=self._navigate)
        self._sidebar.pack(side="left", fill="y")

        # Thin divider
        tk.Frame(root_frame, bg=THEME["border"], width=1).pack(side="left", fill="y")

        # Content area (stack of views, only one visible at a time)
        self._content_area = tk.Frame(root_frame, bg=THEME["bg_dark"])
        self._content_area.pack(side="left", fill="both", expand=True)

        # Build all views
        self._inbox_view = InboxView(
            self._content_area,
            on_select=self._open_email,
        )
        self._inbox_view.set_refresh_callback(self._fetch_inbox)

        self._compose_view = ComposeView(
            self._content_area,
            on_send=self._send_email,
        )

        self._email_view = EmailView(
            self._content_area,
            on_back=self._go_back_to_inbox,
            on_reply=self._reply_to_email,
            on_fetch_full=self._fetch_full_email,
        )

        self._sent_frame = tk.Frame(self._content_area, bg=THEME["bg_dark"])
        self._sent_inbox = InboxView(self._sent_frame, on_select=self._open_email)
        self._sent_inbox.set_refresh_callback(self._fetch_sent)
        self._sent_inbox.pack(fill="both", expand=True)

        self._settings_view = SettingsView(self._content_area)

        # Map section names to frames
        self._views = {
            "inbox": self._inbox_view,
            "compose": self._compose_view,
            "email_detail": self._email_view,
            "sent": self._sent_frame,
            "settings": self._settings_view,
        }

        # Status bar
        self._status_bar = tk.Frame(self, bg=THEME["bg_medium"], height=26)
        self._status_bar.pack(fill="x", side="bottom")
        self._status_bar.pack_propagate(False)

        self._status_var = tk.StringVar(value="Ready")
        tk.Label(
            self._status_bar,
            textvariable=self._status_var,
            font=FONTS["small"],
            bg=THEME["bg_medium"],
            fg=THEME["text_muted"],
            anchor="w",
        ).pack(side="left", padx=12)

        # Show inbox by default
        self._show_view("inbox")

    def _apply_style(self):
        """Apply ttk style for scrollbars."""
        from tkinter import ttk
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Vertical.TScrollbar",
            gripcount=0,
            background=THEME["bg_light"],
            darkcolor=THEME["bg_light"],
            lightcolor=THEME["bg_light"],
            troughcolor=THEME["bg_medium"],
            bordercolor=THEME["bg_medium"],
            arrowcolor=THEME["text_muted"],
        )

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def _navigate(self, section: str):
        self._current_section = section
        self._show_view(section)

        if section == "inbox" and not self._inbox_emails:
            self._fetch_inbox()
        elif section == "sent" and not self._sent_emails:
            self._fetch_sent()

    def _show_view(self, name: str):
        for view in self._views.values():
            view.pack_forget()
        if name in self._views:
            self._views[name].pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # Inbox / Sent fetching
    # ------------------------------------------------------------------

    def _fetch_inbox(self):
        self._inbox_view.show_loading("Connecting to inbox...")
        self._set_status("Fetching inbox...", THEME["text_secondary"])

        def _worker():
            def _progress(msg):
                self.after(0, lambda m=msg: self._inbox_view.show_loading(m))

            ok, msg, emails = self._imap.fetch_inbox(
                limit=config.INBOX_FETCH_LIMIT,
                progress_callback=_progress,
            )
            self.after(0, lambda: self._on_inbox_fetched(ok, msg, emails))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_inbox_fetched(self, ok: bool, msg: str, emails: List[Dict]):
        if ok:
            self._inbox_emails = emails
            self._inbox_view.populate(emails)
            self._set_status(f"Inbox: {len(emails)} messages  |  {config.EMAIL_ADDRESS}", THEME["success"])
        else:
            self._inbox_view.show_error(msg)
            self._set_status(f"Error: {msg}", THEME["error"])

    def _fetch_sent(self):
        self._sent_inbox.show_loading("Fetching sent emails...")
        self._set_status("Fetching sent emails...", THEME["text_secondary"])

        def _worker():
            ok, msg, emails = self._imap.fetch_sent(limit=config.INBOX_FETCH_LIMIT)
            self.after(0, lambda: self._on_sent_fetched(ok, msg, emails))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_sent_fetched(self, ok: bool, msg: str, emails: List[Dict]):
        if ok:
            self._sent_emails = emails
            self._sent_inbox.populate(emails)
            self._set_status(msg, THEME["success"])
        else:
            self._sent_inbox.show_error(msg)
            self._set_status(f"Error: {msg}", THEME["error"])

    # ------------------------------------------------------------------
    # Email detail
    # ------------------------------------------------------------------

    def _open_email(self, email: Dict):
        self._show_view("email_detail")
        self._email_view.show_email(email)

    def _go_back_to_inbox(self):
        if self._current_section == "sent":
            self._show_view("sent")
        else:
            self._current_section = "inbox"
            self._sidebar.set_active("inbox")
            self._show_view("inbox")

    def _reply_to_email(self, email: Dict):
        self._current_section = "compose"
        self._sidebar.set_active("compose")
        self._show_view("compose")
        from_addr = email.get("from_addr", "")
        subject = email.get("subject", "")
        if not subject.lower().startswith("re:"):
            subject = "Re: " + subject
        original_body = email.get("body_plain", email.get("body_preview", ""))
        body = f"\n\n--- Original Message ---\nFrom: {email.get('from_name', from_addr)}\nDate: {email.get('date_full', email.get('date', ''))}\n\n{original_body}"
        self._compose_view.prefill(to=from_addr, subject=subject, body=body)

    def _fetch_full_email(self, uid: str) -> Optional[Dict]:
        """Called by EmailView to fetch the full message (blocking, runs in thread)."""
        ok, msg, email = self._imap.fetch_full_email(uid)
        return email if ok else None

    # ------------------------------------------------------------------
    # Send email
    # ------------------------------------------------------------------

    def _send_email(
        self,
        to: str,
        subject: str,
        body: str,
        attachments: List[str],
        status_callback,
    ):
        def _progress(msg):
            self.after(0, lambda m=msg: self._compose_view.set_send_progress(m))

        def _worker():
            ok, msg = self._smtp.send_email(
                to=to,
                subject=subject,
                body=body,
                attachments=attachments if attachments else None,
                progress_callback=_progress,
            )
            self.after(0, lambda: self._on_send_complete(ok, msg, status_callback))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_send_complete(self, ok: bool, msg: str, status_callback):
        status_callback(ok, msg)
        color = THEME["success"] if ok else THEME["error"]
        self._set_status(msg, color)

    # ------------------------------------------------------------------
    # Status bar
    # ------------------------------------------------------------------

    def _set_status(self, text: str, color: str = None):
        self._status_var.set(text)
        if color:
            # Find the label inside status_bar
            for child in self._status_bar.winfo_children():
                if isinstance(child, tk.Label):
                    child.config(fg=color)
                    break

    def run(self):
        self.mainloop()
