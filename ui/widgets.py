"""
UI Виджеты — отдельные компоненты интерфейса.
"""

import tkinter as tk
from tkinter import ttk
from config import Theme


# ============================================================
# Источник в списке
# ============================================================

class SourceItemWidget(tk.Frame):
    """Элемент в списке NDI источников."""

    def __init__(self, parent, info, name, on_select=None, on_mute=None, on_preview=None):
        super().__init__(parent, bg=Theme.BG_MID)
        self.source_name = name
        self.info = info
        self.selected = False
        self.muted = False
        self.on_select = on_select
        self.on_mute = on_mute
        self.on_preview = on_preview
        self._setup_ui()

    def _setup_ui(self):
        border = tk.Frame(self, bg=Theme.BORDER, padx=1, pady=1)
        border.pack(fill="x")

        frame = tk.Frame(border, bg=Theme.BG_LIGHT, padx=10, pady=6)
        frame.pack(fill="x")

        self.status_color_var = tk.StringVar(value=Theme.SUCCESS)
        status_bg = Theme.SUCCESS
        self.status_dot = tk.Frame(frame, bg=status_bg, width=8, height=8)
        self.status_dot.pack(side="left", padx=(0, 8))

        # Поддержка и dict и DemoSource
        if isinstance(self.info, dict):
            short_name = self.info.get("short_name", self.source_name)
            group = self.info.get("group", "")
        else:
            short_name = getattr(self.info, 'short_name', self.source_name)
            group = getattr(self.info, 'group', "")
        self.name_label = tk.Label(
            frame,
            text=short_name,
            bg=Theme.BG_LIGHT,
            fg=Theme.TEXT_PRIMARY,
            font=("Segoe UI", 10),
            anchor="w",
            justify="left",
        )
        self.name_label.pack(side="left", fill="x", expand=True, padx=(0, 8))

        group = self.info.get("group", "")
        if group:
            tk.Label(
                frame,
                text=f"[{group}]",
                bg=Theme.BG_LIGHT,
                fg=Theme.TEXT_SECONDARY,
                font=("Segoe UI", 9),
            ).pack(side="right", padx=(5, 5))

        btn_frame = tk.Frame(frame, bg=Theme.BG_LIGHT)
        btn_frame.pack(side="right")

        self.mute_btn = tk.Button(
            btn_frame, text="🔇", bg=Theme.BG_LIGHT, fg=Theme.TEXT_PRIMARY,
            borderwidth=0, cursor="hand2", width=2, font=("Arial", 10),
            command=self._toggle_mute,
        )
        self.mute_btn.pack(side="left", padx=2)

        self.preview_btn = tk.Button(
            btn_frame, text="▶", bg=Theme.BG_LIGHT, fg=Theme.ACCENT,
            borderwidth=0, cursor="hand2", width=2, font=("Arial", 10),
            command=self._toggle_preview,
        )
        self.preview_btn.pack(side="left", padx=2)

        self.bind("<Button-1>", self._on_click)
        frame.bind("<Button-1>", self._on_click)

    def _on_click(self, event):
        if self.on_select:
            self.on_select(self.source_name)

    def _toggle_mute(self, event=None):
        self.muted = not self.muted
        status_color = Theme.MUTE_BG if self.muted else Theme.SUCCESS
        self.status_dot.configure(bg=status_color)
        self.mute_btn.configure(text="🔇" if self.muted else "🔊")
        if self.on_mute:
            self.on_mute(self.source_name, self.muted)

    def _toggle_preview(self, event=None):
        if self.on_preview:
            self.on_preview(self.source_name)

    def set_selected(self, value):
        self.selected = value
        if value:
            self.configure(bg=Theme.ACCENT)
            self.name_label.configure(fg=Theme.TEXT_PRIMARY, font=("Segoe UI", 10, "bold"))
        else:
            self.configure(bg=Theme.BG_MID)
            self.name_label.configure(fg=Theme.TEXT_PRIMARY, font=("Segoe UI", 10))
