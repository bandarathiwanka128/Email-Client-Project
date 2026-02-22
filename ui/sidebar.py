"""
ui/sidebar.py - Left navigation sidebar with icon buttons.
"""

import tkinter as tk
from tkinter import ttk
from config import THEME, FONTS


class Sidebar(tk.Frame):
    """
    Vertical navigation sidebar.

    Emits a callback(section_name) when a nav item is clicked.
    Sections: 'inbox', 'compose', 'sent', 'settings'
    """

    NAV_ITEMS = [
        ("inbox",    "Inbox",    "\u2709"),   # ✉
        ("compose",  "Compose",  "\u270f"),   # ✏
        ("sent",     "Sent",     "\u2713"),   # ✓
        ("settings", "Settings", "\u2699"),   # ⚙
    ]

    def __init__(self, parent, on_navigate, **kwargs):
        super().__init__(
            parent,
            bg=THEME["bg_medium"],
            width=200,
            **kwargs,
        )
        self.on_navigate = on_navigate
        self._active = "inbox"
        self._buttons: dict[str, tk.Frame] = {}

        self.pack_propagate(False)
        self._build()

    def _build(self):
        # App logo / title
        logo_frame = tk.Frame(self, bg=THEME["bg_medium"])
        logo_frame.pack(fill="x", pady=(20, 10))

        tk.Label(
            logo_frame,
            text="\u2709",
            font=("Segoe UI", 24),
            bg=THEME["bg_medium"],
            fg=THEME["accent"],
        ).pack()

        tk.Label(
            logo_frame,
            text="Mail",
            font=FONTS["title"],
            bg=THEME["bg_medium"],
            fg=THEME["text_primary"],
        ).pack()

        # Divider
        tk.Frame(self, bg=THEME["border"], height=1).pack(fill="x", padx=16, pady=10)

        # Navigation buttons
        for key, label, icon in self.NAV_ITEMS:
            self._build_nav_item(key, label, icon)

        # Spacer pushes nothing to bottom; fill remaining
        tk.Frame(self, bg=THEME["bg_medium"]).pack(fill="both", expand=True)

        # Bottom: current account
        tk.Frame(self, bg=THEME["border"], height=1).pack(fill="x", padx=16, pady=5)
        self._build_account_footer()

    def _build_nav_item(self, key: str, label: str, icon: str):
        is_active = key == self._active

        container = tk.Frame(
            self,
            bg=THEME["selected"] if is_active else THEME["bg_medium"],
            cursor="hand2",
        )
        container.pack(fill="x", padx=10, pady=2)

        # Left accent bar
        accent_bar = tk.Frame(
            container,
            bg=THEME["accent"] if is_active else THEME["bg_medium"],
            width=3,
        )
        accent_bar.pack(side="left", fill="y")

        inner = tk.Frame(
            container,
            bg=THEME["selected"] if is_active else THEME["bg_medium"],
        )
        inner.pack(side="left", fill="both", expand=True, padx=(8, 10), pady=8)

        icon_lbl = tk.Label(
            inner,
            text=icon,
            font=("Segoe UI", 14),
            bg=inner["bg"],
            fg=THEME["accent"] if is_active else THEME["text_secondary"],
        )
        icon_lbl.pack(side="left", padx=(0, 8))

        text_lbl = tk.Label(
            inner,
            text=label,
            font=FONTS["default"],
            bg=inner["bg"],
            fg=THEME["text_primary"] if is_active else THEME["text_secondary"],
            anchor="w",
        )
        text_lbl.pack(side="left", fill="x", expand=True)

        self._buttons[key] = (container, accent_bar, inner, icon_lbl, text_lbl)

        # Bind click to all child widgets
        for widget in (container, inner, accent_bar, icon_lbl, text_lbl):
            widget.bind("<Button-1>", lambda e, k=key: self._on_click(k))
            widget.bind("<Enter>", lambda e, c=container, i=inner, il=icon_lbl, tl=text_lbl, k=key: self._on_hover(c, i, il, tl, k))
            widget.bind("<Leave>", lambda e, k=key: self._refresh_item(k))

    def _build_account_footer(self):
        import config
        footer = tk.Frame(self, bg=THEME["bg_medium"])
        footer.pack(fill="x", padx=10, pady=(0, 15))

        avatar = tk.Label(
            footer,
            text="U",
            font=FONTS["heading"],
            bg=THEME["accent"],
            fg=THEME["bg_dark"],
            width=2,
            height=1,
        )
        avatar.pack(side="left", padx=(0, 8))

        tk.Label(
            footer,
            text=config.EMAIL_ADDRESS,
            font=FONTS["small"],
            bg=THEME["bg_medium"],
            fg=THEME["text_secondary"],
            anchor="w",
            wraplength=140,
        ).pack(side="left", fill="x", expand=True)

    def _on_click(self, key: str):
        self._active = key
        for k in self._buttons:
            self._refresh_item(k)
        self.on_navigate(key)

    def _on_hover(self, container, inner, icon_lbl, text_lbl, key):
        if key != self._active:
            container.config(bg=THEME["bg_light"])
            inner.config(bg=THEME["bg_light"])
            icon_lbl.config(bg=THEME["bg_light"], fg=THEME["text_primary"])
            text_lbl.config(bg=THEME["bg_light"], fg=THEME["text_primary"])

    def _refresh_item(self, key: str):
        if key not in self._buttons:
            return
        container, accent_bar, inner, icon_lbl, text_lbl = self._buttons[key]
        is_active = key == self._active
        bg = THEME["selected"] if is_active else THEME["bg_medium"]
        container.config(bg=bg)
        inner.config(bg=bg)
        accent_bar.config(bg=THEME["accent"] if is_active else THEME["bg_medium"])
        icon_lbl.config(
            bg=bg,
            fg=THEME["accent"] if is_active else THEME["text_secondary"],
        )
        text_lbl.config(
            bg=bg,
            fg=THEME["text_primary"] if is_active else THEME["text_secondary"],
        )

    def set_active(self, key: str):
        """Programmatically mark a section as active."""
        self._active = key
        for k in self._buttons:
            self._refresh_item(k)
