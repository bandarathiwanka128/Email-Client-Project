"""
ui/inbox_view.py - Scrollable inbox email list.
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Dict, Any, Callable, Optional
from config import THEME, FONTS


class InboxView(tk.Frame):
    """
    Displays a scrollable list of email summaries.
    Calls on_select(email_dict) when a row is clicked.
    """

    def __init__(self, parent, on_select: Callable, **kwargs):
        super().__init__(parent, bg=THEME["bg_dark"], **kwargs)
        self.on_select = on_select
        self._emails: List[Dict[str, Any]] = []
        self._selected_index: Optional[int] = None
        self._row_frames: List[tk.Frame] = []
        self._build()

    def _build(self):
        # Header bar
        header = tk.Frame(self, bg=THEME["bg_medium"])
        header.pack(fill="x")

        tk.Label(
            header,
            text="Inbox",
            font=FONTS["title"],
            bg=THEME["bg_medium"],
            fg=THEME["text_primary"],
        ).pack(side="left", padx=20, pady=14)

        self._count_label = tk.Label(
            header,
            text="",
            font=FONTS["small"],
            bg=THEME["bg_medium"],
            fg=THEME["text_muted"],
        )
        self._count_label.pack(side="left", padx=4)

        # Refresh button
        self._refresh_btn = tk.Button(
            header,
            text="⟳  Refresh",
            font=FONTS["small"],
            bg=THEME["accent"],
            fg=THEME["bg_dark"],
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._on_refresh,
            activebackground=THEME["accent_hover"],
            activeforeground=THEME["bg_dark"],
        )
        self._refresh_btn.pack(side="right", padx=16, pady=10)

        # Status / loading label
        self._status_label = tk.Label(
            self,
            text="Click Refresh to load emails",
            font=FONTS["default"],
            bg=THEME["bg_dark"],
            fg=THEME["text_muted"],
        )
        self._status_label.pack(pady=20)

        # Scrollable email list
        list_container = tk.Frame(self, bg=THEME["bg_dark"])
        list_container.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(
            list_container,
            bg=THEME["bg_dark"],
            highlightthickness=0,
            bd=0,
        )
        scrollbar = ttk.Scrollbar(
            list_container,
            orient="vertical",
            command=self._canvas.yview,
        )
        self._canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._list_frame = tk.Frame(self._canvas, bg=THEME["bg_dark"])
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._list_frame, anchor="nw"
        )

        self._list_frame.bind("<Configure>", self._on_frame_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)

        # Mouse wheel scrolling
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Reference to parent app for refresh
        self._refresh_callback: Optional[Callable] = None

    def set_refresh_callback(self, cb: Callable):
        """Set the function called when Refresh is clicked."""
        self._refresh_callback = cb

    def _on_refresh(self):
        if self._refresh_callback:
            self._refresh_callback()

    def _on_frame_configure(self, event):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def show_loading(self, message: str = "Loading emails..."):
        """Show a loading/status message."""
        self._status_label.config(text=message, fg=THEME["text_secondary"])
        self._refresh_btn.config(state="disabled")
        self._clear_list()

    def show_error(self, message: str):
        """Show an error message in the list area."""
        self._clear_list()
        self._status_label.config(text=f"Error: {message}", fg=THEME["error"])
        self._refresh_btn.config(state="normal")

    def show_empty(self):
        """Show empty-state message."""
        self._clear_list()
        self._status_label.config(text="No emails found.", fg=THEME["text_muted"])
        self._refresh_btn.config(state="normal")

    def populate(self, emails: List[Dict[str, Any]]):
        """Render the list of email dicts."""
        self._emails = emails
        self._selected_index = None
        self._clear_list()
        self._refresh_btn.config(state="normal")

        if not emails:
            self.show_empty()
            return

        self._status_label.config(text="")
        count = len(emails)
        self._count_label.config(text=f"{count} message{'s' if count != 1 else ''}")

        for i, em in enumerate(emails):
            self._build_row(i, em)

    def _clear_list(self):
        for frame in self._row_frames:
            frame.destroy()
        self._row_frames.clear()
        self._count_label.config(text="")

    def _build_row(self, index: int, em: Dict[str, Any]):
        has_attach = em.get("has_attachments", False)

        row = tk.Frame(
            self._list_frame,
            bg=THEME["bg_dark"],
            cursor="hand2",
        )
        row.pack(fill="x", padx=12, pady=3)
        self._row_frames.append(row)

        # Inner card
        card = tk.Frame(
            row,
            bg=THEME["bg_medium"],
            padx=14,
            pady=10,
        )
        card.pack(fill="x")

        # Top row: sender name + date
        top = tk.Frame(card, bg=THEME["bg_medium"])
        top.pack(fill="x")

        sender_label = tk.Label(
            top,
            text=em.get("from_name", em.get("from_addr", "Unknown")),
            font=FONTS["heading"],
            bg=THEME["bg_medium"],
            fg=THEME["text_primary"],
            anchor="w",
        )
        sender_label.pack(side="left", fill="x", expand=True)

        date_label = tk.Label(
            top,
            text=em.get("date", ""),
            font=FONTS["small"],
            bg=THEME["bg_medium"],
            fg=THEME["text_muted"],
            anchor="e",
        )
        date_label.pack(side="right")

        # Subject row
        subj_row = tk.Frame(card, bg=THEME["bg_medium"])
        subj_row.pack(fill="x", pady=(2, 0))

        subject_label = tk.Label(
            subj_row,
            text=em.get("subject", "(No subject)"),
            font=FONTS["default"],
            bg=THEME["bg_medium"],
            fg=THEME["text_secondary"],
            anchor="w",
        )
        subject_label.pack(side="left", fill="x", expand=True)

        if has_attach:
            tk.Label(
                subj_row,
                text="📎",
                font=FONTS["small"],
                bg=THEME["bg_medium"],
                fg=THEME["accent"],
            ).pack(side="right")

        # Preview row
        preview_label = tk.Label(
            card,
            text=em.get("body_preview", ""),
            font=FONTS["small"],
            bg=THEME["bg_medium"],
            fg=THEME["text_muted"],
            anchor="w",
            wraplength=500,
            justify="left",
        )
        preview_label.pack(fill="x", pady=(3, 0))

        # Separator line
        tk.Frame(row, bg=THEME["border"], height=1).pack(fill="x", padx=0)

        # Bind click / hover to all widgets in the row
        all_widgets = [row, card, top, subj_row, sender_label, date_label,
                       subject_label, preview_label]
        for w in all_widgets:
            w.bind("<Button-1>", lambda e, idx=index: self._on_row_click(idx))
            w.bind("<Enter>", lambda e, c=card, sr=subj_row, t=top: self._on_row_hover(c, sr, t, True))
            w.bind("<Leave>", lambda e, c=card, sr=subj_row, t=top: self._on_row_hover(c, sr, t, False))

    def _on_row_hover(self, card, subj_row, top, entering: bool):
        color = THEME["bg_light"] if entering else THEME["bg_medium"]
        card.config(bg=color)
        subj_row.config(bg=color)
        top.config(bg=color)

    def _on_row_click(self, index: int):
        self._selected_index = index
        if self._emails and index < len(self._emails):
            self.on_select(self._emails[index])
