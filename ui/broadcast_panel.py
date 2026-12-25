"""
Broadcast Panel дизайн — Program + Preview + Sources.
Стандартный формат видеосвитчера (ATEM, vMix, OBS).
"""

import tkinter as tk
from tkinter import ttk
from config import Theme


# ============================================================
# Цветовая схема Broadcast Panel
# ============================================================

class BroadcastColors:
    """Цвета broadcast panel."""
    BG_DARK = "#1a1a1a"
    BG_MID = "#2a2a2a"
    BG_LIGHT = "#3a3a3a"
    BG_HOVER = "#4a4a4a"
    PANEL_BG = "#252525"
    BORDER = "#111111"
    TEXT = "#e0e0e0"
    TEXT_DIM = "#888888"
    
    # Индикаторы
    PROGRAM = "#e43a3a"  # Красный — в эфире
    PROGRAM_DIM = "#8b2020"
    PREVIEW = "#e68600"  # Оранжевый — готово к переключению
    PREVIEW_DIM = "#8b5a00"
    IDLE = "#555555"
    
    # Кнопки
    BTN_CUT = "#00b33e"
    BTN_CUT_HOVER = "#00d254"
    BTN_FADE = "#365cbd"
    BTN_FADE_HOVER = "#4a7fd4"
    
    # Источники
    SOURCE_BG = "#2a2a2a"
    SOURCE_SELECTED = "#365cbd"
    SOURCE_PROGRAM = "#e43a3a"
    MONITOR_BG = "#000000"
    TOOLBAR_BG = "#333333"


# ============================================================
# Broadcast Monitor — монитор сцены
# ============================================================

class BroadcastMonitor(tk.Frame):
    """Монитор сцены с индикатором Program/Preview."""
    
    def __init__(self, parent, title="PROGRAM", mode="program", size=(640, 360), **kwargs):
        super().__init__(parent, **kwargs)
        self.title = title
        self.mode = mode  # "program" или "preview"
        self.size = size
        self.photo = None
        
        # Заголовок с индикатором
        self.header = tk.Frame(self, bg=BroadcastColors.BORDER, padx=8, pady=4)
        self.header.pack(fill="x")
        
        # Название сцены
        tk.Label(
            self.header,
            text=title,
            bg=BroadcastColors.BORDER,
            fg=BroadcastColors.TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        
        # Индикатор статуса
        indicator_color = BroadcastColors.PROGRAM if mode == "program" else BroadcastColors.PREVIEW
        self.status_indicator = tk.Canvas(
            self.header,
            width=12,
            height=12,
            bg=indicator_color,
            highlightthickness=0,
        )
        self.status_indicator.pack(side="right")
        self.status_indicator.create_oval(2, 2, 10, 10, fill=BroadcastColors.TEXT)
        
        # Видео область
        self.video_canvas = tk.Canvas(
            self,
            bg=BroadcastColors.MONITOR_BG,
            highlightthickness=0,
            width=size[0],
            height=size[1],
        )
        self.video_canvas.pack(fill="both", expand=True, padx=4, pady=4)
        
        self.set_placeholder()
    
    def set_frame(self, img):
        """Устанавливает кадр в монитор (оптимизированно)."""
        if img is None:
            return
        
        try:
            from PIL import Image
            max_w, max_h = self.size
            ratio = min(max_w / img.width, max_h / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            resized = img.resize(new_size, Image.LANCZOS)
            
            import base64
            import io
            buf = io.BytesIO()
            resized.save(buf, format='PNG')
            png_data = buf.getvalue()
            b64_data = base64.b64encode(png_data).decode('ascii')
            self.photo = tk.PhotoImage(data=b64_data)
            
            self.video_canvas.delete("all")
            if self.photo:
                self.video_canvas.create_image(
                    self.size[0] // 2,
                    self.size[1] // 2,
                    image=self.photo,
                    anchor="center"
                )
        except Exception:
            pass
    
    def set_placeholder(self, text="Нет сигнала"):
        """Устанавливает заглушку."""
        self.video_canvas.delete("all")
        self.video_canvas.create_text(
            self.size[0] // 2,
            self.size[1] // 2,
            text=text,
            fill=BroadcastColors.TEXT_DIM,
            font=("Segoe UI", 12)
        )
    
    def set_source_name(self, name):
        """Устанавливает имя источника на мониторе."""
        short = name.split(".")[-1] if "." in name else name
        self.header.winfo_children()[0].configure(text=f"{self.title} — {short}")


# ============================================================
# Broadcast Buttons — кнопки CUT/FADE
# ============================================================

class BroadcastButtons(tk.Frame):
    """Кнопки переключения сцен."""
    
    def __init__(self, parent, on_cut=None, on_fade=None, **kwargs):
        super().__init__(parent, bg=BroadcastColors.BORDER, **kwargs)
        
        # CUT кнопка
        self.cut_btn = tk.Button(
            self,
            text="CUT",
            bg=BroadcastColors.BTN_CUT,
            fg=BroadcastColors.TEXT,
            font=("Segoe UI", 10, "bold"),
            bd=0,
            relief="flat",
            padx=16,
            pady=8,
            cursor="hand2",
            activebackground=BroadcastColors.BTN_CUT_HOVER,
            activeforeground=BroadcastColors.TEXT,
            command=on_cut,
        )
        self.cut_btn.pack(side="left", padx=4, expand=True)
        
        # FADE кнопка
        self.fade_btn = tk.Button(
            self,
            text="FADE",
            bg=BroadcastColors.BTN_FADE,
            fg=BroadcastColors.TEXT,
            font=("Segoe UI", 10, "bold"),
            bd=0,
            relief="flat",
            padx=16,
            pady=8,
            cursor="hand2",
            activebackground=BroadcastColors.BTN_FADE_HOVER,
            activeforeground=BroadcastColors.TEXT,
            command=on_fade,
        )
        self.fade_btn.pack(side="right", padx=4, expand=True)
    
    def update_buttons(self, pgm_source, pvs_source):
        """Обновляет состояние кнопок."""
        if pgm_source and pvs_source:
            self.cut_btn.configure(state="normal")
            self.fade_btn.configure(state="normal")
        else:
            self.cut_btn.configure(state="disabled")
            self.fade_btn.configure(state="disabled")


# ============================================================
# Broadcast Source List — список источников
# ============================================================

class BroadcastSourceList(tk.Frame):
    """Список NDI источников в стиле broadcast panel."""
    
    def __init__(self, parent, on_select=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.on_select = on_select
        self.selected = None
        self.items = {}
        
        # Заголовок
        self.header = tk.Frame(self, bg=BroadcastColors.BORDER, padx=8, pady=6)
        self.header.pack(fill="x")
        
        tk.Label(
            self.header,
            text="📡 NDI Источники",
            bg=BroadcastColors.BORDER,
            fg="#00b33e",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        
        # Список источников
        self.canvas = tk.Canvas(
            self,
            bg=BroadcastColors.SOURCE_BG,
            highlightthickness=0,
            bd=0,
        )
        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )
        self.scrollable = tk.Frame(self.canvas, bg=BroadcastColors.SOURCE_BG)
        
        self.scrollable.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
    
    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def add_source(self, name, info, is_program=False):
        """Добавляет источник в список."""
        short = info.get("short_name", name.split(".")[-1])
        
        # Фон элемента
        item_bg = tk.Frame(
            self.scrollable,
            bg=BroadcastColors.SOURCE_BG,
            bd=1,
            relief="solid",
        )
        item_bg.pack(fill="x", padx=2, pady=2)
        item_bg.bind("<Enter>", lambda e: item_bg.configure(bg=BroadcastColors.BG_HOVER))
        item_bg.bind("<Leave>", lambda e: item_bg.configure(bg=BroadcastColors.SOURCE_BG))
        
        # Выделение для Program
        if is_program:
            item_bg.configure(bg=BroadcastColors.SOURCE_PROGRAM)
            item_bg.bind("<Enter>", lambda e: item_bg.configure(bg=BroadcastColors.SOURCE_PROGRAM))
            item_bg.bind("<Leave>", lambda e: item_bg.configure(bg=BroadcastColors.SOURCE_PROGRAM))
        
        # Индикатор
        dot = tk.Canvas(
            item_bg,
            width=10,
            height=10,
            bg=BroadcastColors.SOURCE_BG,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        dot.pack(side="left", padx=4, pady=3)
        dot.create_oval(2, 2, 8, 8, fill=BroadcastColors.SOURCE_PROGRAM if is_program else BroadcastColors.TEXT_DIM)
        dot.bind("<Button-1>", lambda e: self.on_source_selected(name))
        
        # Название
        tk.Label(
            item_bg,
            text=f"{short}",
            bg=BroadcastColors.SOURCE_BG,
            fg=BroadcastColors.TEXT,
            font=("Segoe UI", 9, "bold" if is_program else "normal"),
            padx=4,
            pady=2,
        ).pack(side="left", fill="x", expand=True)
        
        # Кнопка Preview
        pvs_btn = tk.Button(
            item_bg,
            text="PVS",
            bg=BroadcastColors.PREVIEW_DIM,
            fg=BroadcastColors.TEXT,
            font=("Segoe UI", 7, "bold"),
            bd=0,
            relief="flat",
            padx=4,
            pady=2,
            cursor="hand2",
            command=lambda n=name: self.on_preview(n),
        )
        pvs_btn.pack(side="right", padx=4)
        pvs_btn.bind("<Button-1>", lambda e, n=name: self.on_preview(n))
        
        self.items[name] = item_bg
    
    def remove_source(self, name):
        """Удаляет источник из списка."""
        if name in self.items:
            self.items[name].destroy()
            del self.items[name]
    
    def on_source_selected(self, name):
        """Обработка выбора источника."""
        if self.selected and self.selected in self.items:
            self.items[self.selected].configure(bg=BroadcastColors.SOURCE_BG)
        
        self.selected = name
        if name in self.items:
            self.items[name].configure(bg=BroadcastColors.SOURCE_SELECTED)
        
        if self.on_select:
            self.on_select(name)
    
    def on_preview(self, name):
        """Кнопка добавления в Preview."""
        if self.on_select:
            self.on_select(name, as_preview=True)
    
    def update_sources(self, sources, program_source=None):
        """Обновляет список источников."""
        current = set(sources.keys())
        existing = set(self.items.keys())
        
        for name in existing - current:
            self.remove_source(name)
        
        for name, info in sources.items():
            is_program = (name == program_source)
            if name not in self.items:
                self.add_source(name, info, is_program=is_program)
            elif is_program:
                # Обновляем выделение
                self.items[name].configure(bg=BroadcastColors.SOURCE_PROGRAM)
    
    def set_program_highlight(self, name):
        """Выделяет источник как Program."""
        for n, widget in self.items.items():
            if n == name:
                widget.configure(bg=BroadcastColors.SOURCE_PROGRAM)
            else:
                widget.configure(bg=BroadcastColors.SOURCE_BG)


# ============================================================
# Broadcast Toolbar
# ============================================================

class BroadcastToolbar(tk.Frame):
    """Верхняя панель."""
    
    def __init__(self, parent, mode="LIVE", **kwargs):
        super().__init__(parent, bg=BroadcastColors.TOOLBAR_BG, **kwargs)
        
        tk.Label(
            self,
            text="🎛️ NDI Broadcast Panel",
            bg=BroadcastColors.TOOLBAR_BG,
            fg="#365cbd",
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left", padx=12, pady=8)
        
        mode_color = "#00b33e" if mode == "LIVE" else "#e68600"
        mode_text = "LIVE" if mode == "LIVE" else "DEMO"
        tk.Label(
            self,
            text=f"● {mode_text}",
            bg=mode_color,
            fg=BroadcastColors.TEXT,
            font=("Segoe UI", 8, "bold"),
            padx=6,
            pady=2,
            bd=1,
            relief="solid",
        ).pack(side="right", padx=8)


# ============================================================
# Broadcast Status Bar
# ============================================================

class BroadcastStatusBar(tk.Frame):
    """Строка статуса."""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=BroadcastColors.PROGRAM, **kwargs)
        
        self.status_label = tk.Label(
            self,
            text="Готово",
            bg=BroadcastColors.PROGRAM,
            fg=BroadcastColors.TEXT,
            font=("Segoe UI", 8),
            padx=8,
            pady=4,
        )
        self.status_label.pack(fill="x")
    
    def set_status(self, text):
        self.status_label.configure(text=text)
