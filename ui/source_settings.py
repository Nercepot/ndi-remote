"""
Настройка рядов источников: какой источник в верхнем ряду (PGM),
какой во втором ряду (PVS). Конфигурация хранится в config_sources.json.
"""

import os
import json
import tkinter as tk

CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "config_sources.json",
)

BG = "#0F172A"
PANEL = "#1E293B"
CARD = "#334155"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
PROGRAM = "#DC2626"
PREVIEW = "#F59E0B"
ACCENT = "#3B82F6"


def load_source_config():
    """Загружает {"pgm_row": [...], "pvs_row": [...]} из config_sources.json."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return {
            "pgm_row": [str(n) for n in cfg.get("pgm_row", [])],
            "pvs_row": [str(n) for n in cfg.get("pvs_row", [])],
        }
    except Exception:
        return {"pgm_row": [], "pvs_row": []}


def save_source_config(cfg):
    """Сохраняет конфигурацию рядов."""
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {"pgm_row": list(cfg.get("pgm_row", [])),
             "pvs_row": list(cfg.get("pvs_row", []))},
            f, ensure_ascii=False, indent=2,
        )


class SourceSettingsDialog(tk.Toplevel):
    """
    Диалог назначения источников по рядам.

    Слева — список доступных источников, справа — два ряда:
    PGM (верхний) и PVS (второй). Кнопками источник переносится
    в нужный ряд или убирается из него.
    """

    def __init__(self, parent, sources, config, on_apply):
        super().__init__(parent)
        self.title("Настройка источников")
        self.geometry("680x440")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.on_apply = on_apply
        self.pgm_row = list(config.get("pgm_row", []))
        self.pvs_row = list(config.get("pvs_row", []))

        # Список источников (актуальный)
        self.source_names = list(sources)

        self._build_ui()
        self._refresh()

    def _build_ui(self):
        # --- заголовок ---
        tk.Label(self, text="NDI-источники по рядам", bg=BG, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 2))
        tk.Label(self, text="Верхний ряд — Program (PGM), второй — Preview (PVS)",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack()

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)

        # --- колонка «доступные источники» ---
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="y")
        tk.Label(left, text="Доступные источники", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.available_list = tk.Listbox(
            left, width=28, height=14, bg=PANEL, fg=TEXT,
            selectbackground=ACCENT, selectforeground="#FFFFFF",
            highlightthickness=0, font=("Segoe UI", 9))
        self.available_list.pack(fill="y", expand=True)
        self.available_list.bind("<Double-Button-1>", self._to_pgm)

        # --- кнопки между колонками ---
        mid = tk.Frame(body, bg=BG)
        mid.pack(side="left", padx=10)

        def btn(text, color, command):
            return tk.Button(mid, text=text, bg=color, fg=TEXT, bd=0,
                             font=("Segoe UI", 9, "bold"), padx=10, pady=6,
                             command=command)

        btn("→ PGM ▸", PROGRAM, self._to_pgm).pack(pady=(40, 6))
        btn("→ PVS ▸", PREVIEW, self._to_pvs).pack(pady=6)

        # --- колонка рядов ---
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="y")

        pgm_box = tk.Frame(right, bg=BG)
        pgm_box.pack(fill="x")
        tk.Label(pgm_box, text="PGM (верхний ряд)", bg=BG, fg=PROGRAM,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.pgm_list = tk.Listbox(
            pgm_box, width=28, height=6, bg=PANEL, fg=TEXT,
            selectbackground=PROGRAM, highlightthickness=0, font=("Segoe UI", 9))
        self.pgm_list.pack(fill="x")

        pvs_box = tk.Frame(right, bg=BG)
        pvs_box.pack(fill="x", pady=(8, 0))
        tk.Label(pvs_box, text="PVS (второй ряд)", bg=BG, fg=PREVIEW,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.pvs_list = tk.Listbox(
            pvs_box, width=28, height=6, bg=PANEL, fg=TEXT,
            selectbackground=PREVIEW, highlightthickness=0, font=("Segoe UI", 9))
        self.pvs_list.pack(fill="x")

        tk.Button(right, text="✕ Убрать из ряда", bg=CARD, fg=TEXT, bd=0,
                  font=("Segoe UI", 9), padx=8, pady=4,
                  command=self._remove).pack(anchor="w", pady=(8, 0))

        # --- нижние кнопки ---
        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", padx=16, pady=(0, 14))
        tk.Button(bottom, text="Отмена", bg=CARD, fg=TEXT, bd=0,
                  font=("Segoe UI", 10), padx=16, pady=6,
                  command=self.destroy).pack(side="right")
        tk.Button(bottom, text="Сохранить", bg=ACCENT, fg=TEXT, bd=0,
                  font=("Segoe UI", 10, "bold"), padx=16, pady=6,
                  command=self._save).pack(side="right", padx=(0, 8))

    # --- действия ------------------------------------------------------------

    def _selected_available(self):
        sel = self.available_list.curselection()
        if not sel:
            return None
        return self.source_names[sel[0]]

    def _to_pgm(self, event=None):
        name = self._selected_available()
        if not name:
            return
        if name not in self.pgm_row:
            self.pgm_row.append(name)
        if name in self.pvs_row:
            self.pvs_row.remove(name)
        self._refresh()

    def _to_pvs(self):
        name = self._selected_available()
        if not name:
            return
        if name not in self.pvs_row:
            self.pvs_row.append(name)
        if name in self.pgm_row:
            self.pgm_row.remove(name)
        self._refresh()

    def _remove(self):
        """Убирает выбранный источник из PVS-ряда (если выбран там), иначе из PGM."""
        if self.pvs_list.selection():
            idx = self.pvs_list.curselection()[0]
            self.pvs_row.pop(idx)
        elif self.pgm_list.selection():
            idx = self.pgm_list.curselection()[0]
            self.pgm_row.pop(idx)
        self._refresh()

    def _refresh(self):
        self.available_list.delete(0, "end")
        for n in self.source_names:
            mark = " ●PGM" if n in self.pgm_row else (" ●PVS" if n in self.pvs_row else "")
            self.available_list.insert("end", f"{n.split('.')[-1]}{mark}")

        self.pgm_list.delete(0, "end")
        for n in self.pgm_row:
            self.pgm_list.insert("end", n.split(".")[-1])

        self.pvs_list.delete(0, "end")
        for n in self.pvs_row:
            self.pvs_list.insert("end", n.split(".")[-1])

    def _save(self):
        cfg = {"pgm_row": list(self.pgm_row), "pvs_row": list(self.pvs_row)}
        try:
            save_source_config(cfg)
        except Exception as e:
            print(f"Settings save error: {e}", flush=True)
        if self.on_apply:
            self.on_apply(cfg)
        self.destroy()
