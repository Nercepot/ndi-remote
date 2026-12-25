"""
OBS Studio дизайн для NDI Remote Control.
Профессиональный интерфейс в стиле OBS Studio.
"""

import tkinter as tk
from tkinter import ttk
from config import Theme


# ============================================================
# Цветовая схема OBS Studio
# ============================================================

class OBSColors:
    """Цвета OBS Studio."""
    BG_DARK = "#2b2b2b"
    BG_MID = "#3a3a3a"
    BG_LIGHT = "#454545"
    BG_HOVER = "#505050"
    ACCENT = "#365cbd"  # OBS blue
    ACCENT_HOVER = "#4a7fd4"
    SUCCESS = "#00b33e"  # OBS green
    WARNING = "#e68600"  # OBS orange
    ERROR = "#e43a3a"  # OBS red
    TEXT = "#e0e0e0"
    TEXT_DIM = "#999999"
    BORDER = "#1a1a1a"
    PANEL_BG = "#333333"
    SOURCE_BG = "#2a2a2a"
    MONITOR_BG = "#000000"
    MIXER_BG = "#3a3a3a"
    TOOLBAR_BG = "#454545"


# ============================================================
# OBS Monitor — видео монитор
# ============================================================

class OBSMonitor(tk.Frame):
    """Видеомонитор в стиле OBS Studio."""
    
    def __init__(self, parent, title="Preview", size=(640, 360), **kwargs):
        super().__init__(parent, **kwargs)
        self.title = title
        self.size = size
        self.photo = None
        
        # Заголовок монитора
        self.header = tk.Frame(self, bg=OBSColors.BORDER, padx=8, pady=4)
        self.header.pack(fill="x")
        
        tk.Label(
            self.header,
            text=title,
            bg=OBSColors.BORDER,
            fg=OBSColors.TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        
        self.status_indicator = tk.Canvas(
            self.header,
            width=8,
            height=8,
            bg=OBSColors.TEXT_DIM,
            highlightthickness=0,
        )
        self.status_indicator.pack(side="right")
        
        # Видео область
        self.video_canvas = tk.Canvas(
            self,
            bg=OBSColors.MONITOR_BG,
            highlightthickness=0,
            width=size[0],
            height=size[1],
        )
        self.video_canvas.pack(fill="both", expand=True, padx=4, pady=4)
        
        self.set_placeholder()
    
    def update_status(self, status):
        """Обновляет индикатор статуса."""
        colors = {
            "idle": OBSColors.TEXT_DIM,
            "preview": OBSColors.WARNING,
            "program": OBSColors.SUCCESS,
            "error": OBSColors.ERROR,
        }
        self.status_indicator.configure(bg=colors.get(status, OBSColors.TEXT_DIM))
    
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
            fill=OBSColors.TEXT_DIM,
            font=("Segoe UI", 12)
        )


# ============================================================
# OBS Source List — список источников
# ============================================================

class OBSSourceList(tk.Frame):
    """Список NDI источников в стиле OBS."""
    
    def __init__(self, parent, on_select=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.on_select = on_select
        self.selected = None
        self.items = {}
        
        # Заголовок
        self.header = tk.Frame(self, bg=OBSColors.BORDER, padx=8, pady=6)
        self.header.pack(fill="x")
        
        tk.Label(
            self.header,
            text="Источники NDI",
            bg=OBSColors.BORDER,
            fg=OBSColors.SUCCESS,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        
        # Список источников
        self.canvas = tk.Canvas(
            self,
            bg=OBSColors.SOURCE_BG,
            highlightthickness=0,
            bd=0,
        )
        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )
        self.scrollable = tk.Frame(self.canvas, bg=OBSColors.SOURCE_BG)
        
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
    
    def add_source(self, name, info):
        """Добавляет источник в список."""
        short = info.get("short_name", name.split(".")[-1])
        
        item = tk.Frame(
            self.scrollable,
            bg=OBSColors.SOURCE_BG,
            bd=1,
            relief="solid",
        )
        item.pack(fill="x", padx=4, pady=2)
        item.bind("<Enter>", lambda e: item.configure(bg=OBSColors.BG_HOVER))
        item.bind("<Leave>", lambda e: item.configure(bg=OBSColors.SOURCE_BG))
        item.bind("<Button-1>", lambda e: self.on_source_selected(name))
        
        tk.Label(
            item,
            text=f"📹 {short}",
            bg=OBSColors.SOURCE_BG,
            fg=OBSColors.TEXT,
            font=("Segoe UI", 9),
            padx=8,
            pady=4,
        ).pack(side="left")
        
        self.items[name] = item
    
    def remove_source(self, name):
        """Удаляет источник из списка."""
        if name in self.items:
            self.items[name].destroy()
            del self.items[name]
    
    def on_source_selected(self, name):
        """Обработка выбора источника."""
        if self.selected and self.selected in self.items:
            self.items[self.selected].configure(bg=OBSColors.SOURCE_BG)
        
        self.selected = name
        if name in self.items:
            self.items[name].configure(bg=OBSColors.ACCENT)
        
        if self.on_select:
            self.on_select(name)
    
    def update_sources(self, sources):
        """Обновляет список источников."""
        current = set(sources.keys())
        existing = set(self.items.keys())
        
        for name in existing - current:
            self.remove_source(name)
        
        for name, info in sources.items():
            if name not in self.items:
                self.add_source(name, info)


# ============================================================
# OBS Status Bar — нижняя панель
# ============================================================

class OBSStatusBar(tk.Frame):
    """Строка статуса внизу."""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=OBSColors.ACCENT, **kwargs)
        
        self.status_label = tk.Label(
            self,
            text="Готово",
            bg=OBSColors.ACCENT,
            fg=OBSColors.TEXT,
            font=("Segoe UI", 8),
            padx=8,
            pady=4,
        )
        self.status_label.pack(fill="x")
    
    def set_status(self, text):
        """Устанавливает статус."""
        self.status_label.configure(text=text)


# ============================================================
# OBS Toolbar — верхняя панель
# ============================================================

class OBSToolbar(tk.Frame):
    """Верхняя панель инструментов."""
    
    def __init__(self, parent, mode="LIVE", **kwargs):
        super().__init__(parent, bg=OBSColors.TOOLBAR_BG, **kwargs)
        
        tk.Label(
            self,
            text="NDI Virtual Remote",
            bg=OBSColors.TOOLBAR_BG,
            fg=OBSColors.ACCENT,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left", padx=12, pady=8)
        
        mode_color = OBSColors.SUCCESS if mode == "LIVE" else OBSColors.WARNING
        mode_text = "LIVE" if mode == "LIVE" else "DEMO"
        self.mode_label = tk.Label(
            self,
            text=f"● {mode_text}",
            bg=mode_color,
            fg=OBSColors.TEXT,
            font=("Segoe UI", 8, "bold"),
            padx=6,
            pady=2,
            bd=1,
            relief="solid",
        )
        self.mode_label.pack(side="right", padx=8)
