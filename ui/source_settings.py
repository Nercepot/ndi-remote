"""
Настройка резервных слотов источников: 5 слотов в ряду PGM
(вывод в Program) и 5 слотов в ряду PVS (вывод в Preview).
Конфигурация хранится в config_sources.json.
"""

import os
import json
import tkinter as tk

CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "config_sources.json",
)

SLOTS = 5

BG = "#0F172A"
PANEL = "#1E293B"
CARD = "#334155"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
PROGRAM = "#DC2626"
PREVIEW = "#F59E0B"
ACCENT = "#3B82F6"

EMPTY = "— пусто —"


def _normalize_row(row):
    """Приводит ряд к 5 слотам (None — пустой слот)."""
    out = [str(n) if n else None for n in list(row)[:SLOTS]]
    while len(out) < SLOTS:
        out.append(None)
    return out


def load_source_config():
    """Загружает {"pgm_row": [5 слотов], "pvs_row": [5 слотов]} из config_sources.json."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return {
            "pgm_row": _normalize_row(cfg.get("pgm_row", [])),
            "pvs_row": _normalize_row(cfg.get("pvs_row", [])),
        }
    except Exception:
        return {"pgm_row": [None] * SLOTS, "pvs_row": [None] * SLOTS}


def save_source_config(cfg):
    """Сохраняет конфигурацию слотов (ровно по 5 на ряд, пустые — null)."""
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {"pgm_row": _normalize_row(cfg.get("pgm_row", [])),
             "pvs_row": _normalize_row(cfg.get("pvs_row", []))},
            f, ensure_ascii=False, indent=2,
        )


def rows_are_empty(cfg):
    """True, если в обоих рядах нет ни одного занятого слота."""
    return not any(cfg.get("pgm_row")) and not any(cfg.get("pvs_row"))


class SourceSettingsDialog(tk.Toplevel):
    """
    Диалог резервных слотов: 2 ряда × 5 ячеек.

    Ряд PGM — источники для вывода в Program (эфир),
    ряд PVS — источники для вывода в Preview (предпросмотр).
    Каждая ячейка — выпадающий список с доступными NDI-источниками.
    """

    def __init__(self, parent, sources, config, on_apply):
        super().__init__(parent)
        self.title("Резервные слоты источников")
        self.geometry("1120x280")
        self.minsize(900, 260)
        self.configure(bg=BG)
        self.transient(parent)
        self.grab_set()

        self.on_apply = on_apply
        self.source_names = list(sources)
        self.pgm_vars = []   # tk.StringVar на каждый слот ряда PGM
        self.pvs_vars = []   # tk.StringVar на каждый слот ряда PVS

        self._build_ui()
        self._load_values(config)

    def _build_ui(self):
        tk.Label(self, text="Резервные слоты источников (5 × 2)", bg=BG, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 2))
        tk.Label(self, text="Ряд PGM — вывод в Program (эфир), ряд PVS — вывод в Preview",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack()

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)

        options = [EMPTY] + self.source_names

        def make_row(label, color, store):
            row = tk.Frame(body, bg=BG)
            row.pack(fill="x", pady=6)
            tk.Label(row, text=label, bg=BG, fg=color, width=16, anchor="w",
                     font=("Segoe UI", 10, "bold")).pack(side="left")
            for i in range(SLOTS):
                var = tk.StringVar(value=EMPTY)
                store.append(var)
                cell = tk.Frame(row, bg=BG)
                cell.pack(side="left", padx=4)
                menu = tk.OptionMenu(
                    cell, var, *options,
                    font=("Segoe UI", 9), bg=PANEL, fg=TEXT,
                    activebackground=ACCENT, activeforeground=TEXT,
                    highlightthickness=0, width=26,
                )
                menu["menu"].configure(bg=PANEL, fg=TEXT,
                                       activebackground=ACCENT, font=("Segoe UI", 9))
                menu.pack()

        make_row("PGM → Program", PROGRAM, self.pgm_vars)
        make_row("PVS → Preview", PREVIEW, self.pvs_vars)

        # --- нижние кнопки ---
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=16, pady=(0, 14))
        tk.Button(bottom, text="Отмена", bg=CARD, fg=TEXT, bd=0,
                  font=("Segoe UI", 10), padx=16, pady=6,
                  command=self.destroy).pack(side="right")
        tk.Button(bottom, text="Сохранить", bg=ACCENT, fg=TEXT, bd=0,
                  font=("Segoe UI", 10, "bold"), padx=16, pady=6,
                  command=self._save).pack(side="right", padx=(0, 8))

    # --- значения ------------------------------------------------------------

    def _load_values(self, config):
        pgm = list(config.get("pgm_row", []))
        pvs = list(config.get("pvs_row", []))
        for i, var in enumerate(self.pgm_vars):
            val = pgm[i] if i < len(pgm) else None
            var.set(val if val in self.source_names else EMPTY)
        for i, var in enumerate(self.pvs_vars):
            val = pvs[i] if i < len(pvs) else None
            var.set(val if val in self.source_names else EMPTY)

    def _row_values(self, store):
        values = []
        for var in store:
            val = var.get()
            values.append(None if val in ("", EMPTY) else val)
        return values

    def _save(self):
        cfg = {"pgm_row": self._row_values(self.pgm_vars),
               "pvs_row": self._row_values(self.pvs_vars)}
        try:
            save_source_config(cfg)
        except Exception as e:
            print(f"Settings save error: {e}", flush=True)
        if self.on_apply:
            self.on_apply(cfg)
        self.destroy()