"""
ui/compose_view.py - Compose new email form.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable, Optional, List
import os
from config import THEME, FONTS


def _make_label(parent, text, **kwargs):
    return tk.Label(
        parent,
        text=text,
        font=FONTS["small"],
        bg=THEME["bg_dark"],
        fg=THEME["text_secondary"],
        anchor="w",
        **kwargs,
    )


def _make_entry(parent, textvariable=None, **kwargs):
    e = tk.Entry(
        parent,
        font=FONTS["default"],
        bg=THEME["bg_medium"],
        fg=THEME["text_primary"],
        insertbackground=THEME["text_primary"],
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground=THEME["border"],
        highlightcolor=THEME["accent"],
        **kwargs,
    )
    if textvariable:
        e.config(textvariable=textvariable)
    return e


class ComposeView(tk.Frame):
    """Email composition form with attachment support."""

    def __init__(self, parent, on_send: Callable, **kwargs):
        super().__init__(parent, bg=THEME["bg_dark"], **kwargs)
        self.on_send = on_send
        self._attachments: List[str] = []
        self._attachment_labels: List[tk.Label] = []
        self._build()

    def _build(self):
        # Header
        header = tk.Frame(self, bg=THEME["bg_medium"])
        header.pack(fill="x")
        tk.Label(
            header,
            text="Compose Email",
            font=FONTS["title"],
            bg=THEME["bg_medium"],
            fg=THEME["text_primary"],
        ).pack(side="left", padx=20, pady=14)

        # Scrollable form body
        canvas = tk.Canvas(self, bg=THEME["bg_dark"], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self._form = tk.Frame(canvas, bg=THEME["bg_dark"])
        canvas_window = canvas.create_window((0, 0), window=self._form, anchor="nw")

        self._form.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda e, cw=canvas_window: canvas.itemconfig(cw, width=e.width),
        )

        self._build_form()

    def _build_form(self):
        pad = {"padx": 24, "pady": (8, 0)}
        f = self._form

        # To field
        _make_label(f, "To").pack(fill="x", **pad)
        self._to_var = tk.StringVar()
        self._to_entry = _make_entry(f, textvariable=self._to_var)
        self._to_entry.pack(fill="x", padx=24, pady=(2, 0), ipady=6)

        # Subject field
        _make_label(f, "Subject").pack(fill="x", **pad)
        self._subject_var = tk.StringVar()
        self._subject_entry = _make_entry(f, textvariable=self._subject_var)
        self._subject_entry.pack(fill="x", padx=24, pady=(2, 0), ipady=6)

        # Body field
        _make_label(f, "Body").pack(fill="x", **pad)
        body_frame = tk.Frame(
            f,
            bg=THEME["bg_medium"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
        )
        body_frame.pack(fill="both", expand=True, padx=24, pady=(2, 0))

        body_scroll = tk.Scrollbar(body_frame)
        body_scroll.pack(side="right", fill="y")

        self._body_text = tk.Text(
            body_frame,
            font=FONTS["default"],
            bg=THEME["bg_medium"],
            fg=THEME["text_primary"],
            insertbackground=THEME["text_primary"],
            relief="flat",
            bd=0,
            wrap="word",
            yscrollcommand=body_scroll.set,
            height=14,
        )
        self._body_text.pack(fill="both", expand=True, padx=8, pady=8)
        body_scroll.config(command=self._body_text.yview)

        # Attachments section
        _make_label(f, "Attachments").pack(fill="x", **pad)

        attach_btn_frame = tk.Frame(f, bg=THEME["bg_dark"])
        attach_btn_frame.pack(fill="x", padx=24, pady=(4, 0))

        tk.Button(
            attach_btn_frame,
            text="+ Attach Files",
            font=FONTS["small"],
            bg=THEME["bg_light"],
            fg=THEME["text_primary"],
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._browse_attachments,
            activebackground=THEME["border"],
            activeforeground=THEME["text_primary"],
        ).pack(side="left")

        tk.Button(
            attach_btn_frame,
            text="Clear",
            font=FONTS["small"],
            bg=THEME["bg_light"],
            fg=THEME["text_muted"],
            relief="flat",
            padx=8,
            pady=5,
            cursor="hand2",
            command=self._clear_attachments,
            activebackground=THEME["border"],
            activeforeground=THEME["text_primary"],
        ).pack(side="left", padx=(6, 0))

        # Attachment list display
        self._attach_frame = tk.Frame(f, bg=THEME["bg_dark"])
        self._attach_frame.pack(fill="x", padx=24, pady=(4, 0))

        # Divider
        tk.Frame(f, bg=THEME["border"], height=1).pack(fill="x", padx=24, pady=14)

        # Send button + status
        action_frame = tk.Frame(f, bg=THEME["bg_dark"])
        action_frame.pack(fill="x", padx=24, pady=(0, 20))

        self._send_btn = tk.Button(
            action_frame,
            text="  Send Email  ",
            font=FONTS["heading"],
            bg=THEME["accent"],
            fg=THEME["bg_dark"],
            relief="flat",
            padx=20,
            pady=8,
            cursor="hand2",
            command=self._on_send_click,
            activebackground=THEME["accent_hover"],
            activeforeground=THEME["bg_dark"],
        )
        self._send_btn.pack(side="left")

        self._clear_btn = tk.Button(
            action_frame,
            text="Clear Form",
            font=FONTS["default"],
            bg=THEME["bg_light"],
            fg=THEME["text_secondary"],
            relief="flat",
            padx=12,
            pady=8,
            cursor="hand2",
            command=self.clear_form,
            activebackground=THEME["border"],
            activeforeground=THEME["text_primary"],
        )
        self._clear_btn.pack(side="left", padx=(10, 0))

        # Status message
        self._status_var = tk.StringVar(value="")
        self._status_label = tk.Label(
            f,
            textvariable=self._status_var,
            font=FONTS["small"],
            bg=THEME["bg_dark"],
            fg=THEME["text_secondary"],
            anchor="w",
            wraplength=500,
        )
        self._status_label.pack(fill="x", padx=24, pady=(0, 10))

    # ------------------------------------------------------------------
    # Attachment management
    # ------------------------------------------------------------------

    def _browse_attachments(self):
        files = filedialog.askopenfilenames(
            title="Select files to attach",
            filetypes=[
                ("All files", "*.*"),
                ("PDF files", "*.pdf"),
                ("Images", "*.jpg *.jpeg *.png *.gif *.bmp"),
                ("Documents", "*.doc *.docx *.xls *.xlsx *.txt"),
            ],
        )
        for f in files:
            if f not in self._attachments:
                self._attachments.append(f)
        self._refresh_attachment_display()

    def _clear_attachments(self):
        self._attachments.clear()
        self._refresh_attachment_display()

    def _refresh_attachment_display(self):
        for lbl in self._attachment_labels:
            lbl.destroy()
        self._attachment_labels.clear()

        for filepath in self._attachments:
            basename = os.path.basename(filepath)
            size = os.path.getsize(filepath)
            size_str = self._format_size(size)

            row = tk.Frame(self._attach_frame, bg=THEME["bg_medium"], pady=4)
            row.pack(fill="x", pady=2)

            tk.Label(
                row,
                text="📎",
                font=FONTS["small"],
                bg=THEME["bg_medium"],
                fg=THEME["accent"],
            ).pack(side="left", padx=(8, 4))

            tk.Label(
                row,
                text=f"{basename}  ({size_str})",
                font=FONTS["small"],
                bg=THEME["bg_medium"],
                fg=THEME["text_secondary"],
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            # Remove button
            path_ref = filepath
            tk.Button(
                row,
                text="✕",
                font=FONTS["small"],
                bg=THEME["bg_medium"],
                fg=THEME["text_muted"],
                relief="flat",
                cursor="hand2",
                command=lambda p=path_ref: self._remove_attachment(p),
                activebackground=THEME["bg_light"],
                activeforeground=THEME["error"],
            ).pack(side="right", padx=6)

            self._attachment_labels.append(row)

    def _remove_attachment(self, path: str):
        if path in self._attachments:
            self._attachments.remove(path)
        self._refresh_attachment_display()

    @staticmethod
    def _format_size(size: int) -> str:
        if size < 1024:
            return f"{size} B"
        elif size < 1024 ** 2:
            return f"{size / 1024:.1f} KB"
        else:
            return f"{size / (1024 ** 2):.1f} MB"

    # ------------------------------------------------------------------
    # Send logic
    # ------------------------------------------------------------------

    def _on_send_click(self):
        to = self._to_var.get().strip()
        subject = self._subject_var.get().strip()
        body = self._body_text.get("1.0", "end").strip()

        if not to:
            self._set_status("Please enter a recipient email address.", THEME["error"])
            return
        if not subject:
            self._set_status("Please enter a subject.", THEME["error"])
            return

        self._send_btn.config(state="disabled")
        self._set_status("Sending...", THEME["text_secondary"])

        self.on_send(
            to=to,
            subject=subject,
            body=body,
            attachments=list(self._attachments),
            status_callback=self._on_send_status,
        )

    def _on_send_status(self, success: bool, message: str):
        """Called by app after send completes."""
        self._send_btn.config(state="normal")
        if success:
            self._set_status(f"✓ {message}", THEME["success"])
            self.clear_form()
        else:
            self._set_status(f"✗ {message}", THEME["error"])

    def _set_status(self, text: str, color: str):
        self._status_var.set(text)
        self._status_label.config(fg=color)

    def set_send_progress(self, message: str):
        """Called during send for progress updates."""
        self._set_status(message, THEME["text_secondary"])

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def clear_form(self):
        self._to_var.set("")
        self._subject_var.set("")
        self._body_text.delete("1.0", "end")
        self._clear_attachments()
        self._set_status("", THEME["text_secondary"])

    def prefill(self, to: str = "", subject: str = "", body: str = ""):
        """Pre-fill form fields (e.g., for reply)."""
        self.clear_form()
        self._to_var.set(to)
        self._subject_var.set(subject)
        if body:
            self._body_text.insert("1.0", body)
