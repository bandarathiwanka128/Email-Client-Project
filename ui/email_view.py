"""
ui/email_view.py - Full email detail view with attachment download support.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Dict, Any, Callable, Optional, List
import os
import threading
from config import THEME, FONTS
from attachment_handler import save_attachment, format_size, get_file_icon, get_default_download_dir


class EmailView(tk.Frame):
    """Displays a single email in full detail."""

    def __init__(self, parent, on_back: Callable, on_reply: Callable, on_fetch_full: Callable, **kwargs):
        super().__init__(parent, bg=THEME["bg_dark"], **kwargs)
        self.on_back = on_back
        self.on_reply = on_reply
        self.on_fetch_full = on_fetch_full  # callable(uid) -> email_dict
        self._current_email: Optional[Dict[str, Any]] = None
        self._build()

    def _build(self):
        # Header / toolbar
        toolbar = tk.Frame(self, bg=THEME["bg_medium"])
        toolbar.pack(fill="x")

        tk.Button(
            toolbar,
            text="← Back",
            font=FONTS["default"],
            bg=THEME["bg_medium"],
            fg=THEME["accent"],
            relief="flat",
            padx=10,
            pady=8,
            cursor="hand2",
            command=self.on_back,
            activebackground=THEME["bg_light"],
            activeforeground=THEME["accent"],
        ).pack(side="left", padx=10, pady=8)

        self._reply_btn = tk.Button(
            toolbar,
            text="↩  Reply",
            font=FONTS["default"],
            bg=THEME["accent"],
            fg=THEME["bg_dark"],
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            command=self._on_reply,
            activebackground=THEME["accent_hover"],
            activeforeground=THEME["bg_dark"],
        )
        self._reply_btn.pack(side="right", padx=10, pady=8)

        # Scrollable body
        scroll_container = tk.Frame(self, bg=THEME["bg_dark"])
        scroll_container.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(
            scroll_container,
            bg=THEME["bg_dark"],
            highlightthickness=0,
        )
        scrollbar = tk.Scrollbar(
            scroll_container,
            orient="vertical",
            command=self._canvas.yview,
        )
        self._canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._content = tk.Frame(self._canvas, bg=THEME["bg_dark"])
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._content, anchor="nw"
        )
        self._content.bind(
            "<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfig(self._canvas_window, width=e.width),
        )
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def show_email(self, email: Dict[str, Any]):
        """Display a partially loaded email (from inbox list)."""
        self._current_email = email
        self._render(email)

        # If body is empty, fetch full email in background
        if not email.get("body_plain") and not email.get("body_html"):
            uid = email.get("uid", "")
            if uid:
                self._fetch_full_async(uid)

    def _fetch_full_async(self, uid: str):
        """Fetch the complete email (body + attachments) in a background thread."""
        self._set_loading_indicator(True)

        def _worker():
            result = self.on_fetch_full(uid)
            self.after(0, lambda r=result: self._on_full_fetched(r))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_full_fetched(self, email: Optional[Dict[str, Any]]):
        self._set_loading_indicator(False)
        if email:
            self._current_email = email
            self._render(email)

    def _set_loading_indicator(self, loading: bool):
        if hasattr(self, "_loading_label") and self._loading_label.winfo_exists():
            self._loading_label.destroy()
        if loading:
            self._loading_label = tk.Label(
                self._content,
                text="Loading full message...",
                font=FONTS["small"],
                bg=THEME["bg_dark"],
                fg=THEME["text_muted"],
            )
            self._loading_label.pack(pady=6)

    def _render(self, email: Dict[str, Any]):
        """Clear and redraw the email content area."""
        for widget in self._content.winfo_children():
            widget.destroy()

        pad = {"padx": 24}

        # Subject
        tk.Label(
            self._content,
            text=email.get("subject", "(No subject)"),
            font=FONTS["title"],
            bg=THEME["bg_dark"],
            fg=THEME["text_primary"],
            anchor="w",
            wraplength=700,
            justify="left",
        ).pack(fill="x", pady=(20, 6), **pad)

        # Meta card
        meta_card = tk.Frame(
            self._content,
            bg=THEME["bg_medium"],
            padx=16,
            pady=12,
        )
        meta_card.pack(fill="x", padx=24, pady=(0, 12))

        self._meta_row(meta_card, "From:", f"{email.get('from_name', '')} <{email.get('from_addr', '')}>")
        self._meta_row(meta_card, "To:", email.get("to", ""))
        self._meta_row(meta_card, "Date:", email.get("date_full", email.get("date", "")))

        # Attachments section
        attachments = email.get("attachments", [])
        if attachments:
            self._build_attachment_section(attachments)

        # Separator
        tk.Frame(self._content, bg=THEME["border"], height=1).pack(
            fill="x", **pad, pady=(0, 16)
        )

        # Body
        body = email.get("body_plain", "")
        if not body:
            body = email.get("body_preview", "(No message body)")

        body_frame = tk.Frame(self._content, bg=THEME["bg_medium"], padx=16, pady=16)
        body_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        body_scroll = tk.Scrollbar(body_frame)
        body_scroll.pack(side="right", fill="y")

        body_text = tk.Text(
            body_frame,
            font=FONTS["default"],
            bg=THEME["bg_medium"],
            fg=THEME["text_primary"],
            relief="flat",
            bd=0,
            wrap="word",
            yscrollcommand=body_scroll.set,
            state="normal",
        )
        body_text.insert("1.0", body)
        body_text.config(state="disabled")
        body_text.pack(fill="both", expand=True)
        body_scroll.config(command=body_text.yview)

    def _meta_row(self, parent, label: str, value: str):
        row = tk.Frame(parent, bg=THEME["bg_medium"])
        row.pack(fill="x", pady=2)

        tk.Label(
            row,
            text=label,
            font=FONTS["small"],
            bg=THEME["bg_medium"],
            fg=THEME["text_muted"],
            width=6,
            anchor="w",
        ).pack(side="left")

        tk.Label(
            row,
            text=value or "(unknown)",
            font=FONTS["default"],
            bg=THEME["bg_medium"],
            fg=THEME["text_secondary"],
            anchor="w",
            wraplength=600,
            justify="left",
        ).pack(side="left", fill="x", expand=True)

    def _build_attachment_section(self, attachments: List[Dict[str, Any]]):
        section = tk.Frame(self._content, bg=THEME["bg_dark"])
        section.pack(fill="x", padx=24, pady=(0, 8))

        tk.Label(
            section,
            text=f"Attachments ({len(attachments)})",
            font=FONTS["small"],
            bg=THEME["bg_dark"],
            fg=THEME["text_muted"],
        ).pack(anchor="w", pady=(0, 4))

        for att in attachments:
            self._build_attachment_row(section, att)

    def _build_attachment_row(self, parent, att: Dict[str, Any]):
        row = tk.Frame(parent, bg=THEME["bg_medium"], pady=6, padx=10)
        row.pack(fill="x", pady=2)

        icon = get_file_icon(att.get("filename", ""))
        size_str = format_size(att.get("size", 0))

        tk.Label(
            row,
            text=icon,
            font=FONTS["mono"],
            bg=THEME["bg_medium"],
            fg=THEME["accent"],
        ).pack(side="left", padx=(0, 8))

        tk.Label(
            row,
            text=f"{att.get('filename', 'attachment')}  ({size_str})",
            font=FONTS["default"],
            bg=THEME["bg_medium"],
            fg=THEME["text_secondary"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        tk.Button(
            row,
            text="Download",
            font=FONTS["small"],
            bg=THEME["accent"],
            fg=THEME["bg_dark"],
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
            command=lambda a=att: self._download_attachment(a),
            activebackground=THEME["accent_hover"],
            activeforeground=THEME["bg_dark"],
        ).pack(side="right")

    def _download_attachment(self, att: Dict[str, Any]):
        filename = att.get("filename", "attachment")
        dest_dir = filedialog.askdirectory(
            title="Select folder to save attachment",
            initialdir=get_default_download_dir(),
        )
        if not dest_dir:
            return

        success, result = save_attachment(att, dest_dir)
        if success:
            messagebox.showinfo(
                "Download Complete",
                f"Saved to:\n{result}",
            )
        else:
            messagebox.showerror("Download Failed", result)

    def _on_reply(self):
        if self._current_email:
            self.on_reply(self._current_email)
