"""
vMix стиль — профессиональный видеосвитчер.
Программы: два монитора (Program/Preview) + список источников с PGM/PVS кнопками.
"""

import tkinter as tk
from tkinter import ttk
import numpy as np


# ============================================================
# Цветовая схема vMix
# ============================================================

class VMixColors:
    """Цвета vMix стиля."""
    BG_DARK = "#1e1e1e"
    BG_MID = "#2d2d2d"
    BG_LIGHT = "#3a3a3a"
    BG_HOVER = "#4a4a4a"
    PANEL_BG = "#252525"
    BORDER = "#111111"
    TEXT = "#e0e0e0"
    TEXT_DIM = "#888888"
    
    PROGRAM = "#cc0000"  # Красный — в эфире
    PROGRAM_DIM = "#880000"
    PREVIEW = "#ff9900"  # Оранжевый — готово к переключению
    PREVIEW_DIM = "#885500"
    IDLE = "#444444"
    
    BTN_PGM = "#cc0000"
    BTN_PVS = "#ff9900"
    BTN_CUT = "#00aa44"
    BTN_CUT_HOVER = "#00cc55"
    BTN_FADE = "#3366cc"
    BTN_FADE_HOVER = "#4488ee"
    
    SOURCE_BG = "#2a2a2a"
    SOURCE_SELECTED = "#365cbd"
    MONITOR_BG = "#000000"
    TOOLBAR_BG = "#333333"


# ============================================================
# VMix Monitor — монитор сцены
# ============================================================

class VMixMonitor(tk.Frame):
    """Монитор сцены в стиле vMix."""
    
    def __init__(self, parent, title="PROGRAM", mode="program", accelerator=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.title = title
        self.mode = mode
        self.accordion = accelerator  # Видеоускоритель для ресайза
        self.photo = None
        
        # Заголовок с индикатором
        self.header = tk.Frame(self, bg=VMixColors.BORDER, padx=6, pady=3)
        self.header.pack(fill="x")
        
        # Название
        tk.Label(
            self.header,
            text=title,
            bg=VMixColors.BORDER,
            fg=VMixColors.TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        
        # Индикатор
        indicator_color = VMixColors.PROGRAM if mode == "program" else VMixColors.PREVIEW
        self.status_indicator = tk.Canvas(
            self.header,
            width=10,
            height=10,
            bg=indicator_color,
            highlightthickness=0,
        )
        self.status_indicator.pack(side="right")
        
        # Видео область
        self.video_canvas = tk.Canvas(
            self,
            bg=VMixColors.MONITOR_BG,
            highlightthickness=0,
        )
        self.video_canvas.pack(fill="both", expand=True, padx=3, pady=3)
        
        self.set_placeholder()
    
    def set_frame(self, img):
        """Устанавливает кадр в монитор с видеоускорителем."""
        if img is None:
            return
        
        try:
            # Используем ускоритель если доступен
            if self.accordion:
                try:
                    from PIL import Image
                    if isinstance(img, np.ndarray):
                        img = Image.fromarray(img)
                    img = self.accordion.resize(img, self.video_canvas.winfo_width(), self.video_canvas.winfo_height())
                except Exception:
                    pass  # Fallback на PIL если ускоритель не сработал
            
            # Стандартный ресайз
            from PIL import Image
            max_w = self.video_canvas.winfo_width()
            max_h = self.video_canvas.winfo_height()
            if max_w <= 1:
                max_w = 640
            if max_h <= 1:
                max_h = 360
            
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
                    self.video_canvas.winfo_width() // 2,
                    self.video_canvas.winfo_height() // 2,
                    image=self.photo,
                    anchor="center"
                )
        except Exception:
            pass
    
    def set_placeholder(self, text="Нет сигнала"):
        """Устанавливает заглушку."""
        self.video_canvas.delete("all")
        self.video_canvas.create_text(
            320, 180,
            text=text,
            fill=VMixColors.TEXT_DIM,
            font=("Segoe UI", 12)
        )
    
    def set_source_name(self, name):
        short = name.split(".")[-1] if "." in name else name
        self.header.winfo_children()[0].configure(text=f"{self.title} — {short}")


# ============================================================
# VMix Buttons — кнопки переключения
# ============================================================

class VMixButtons(tk.Frame):
    """Кнопки CUT/FADE в стиле vMix."""
    
    def __init__(self, parent, on_cut=None, on_fade=None, **kwargs):
        super().__init__(parent, bg=VMixColors.BORDER, **kwargs)
        
        self.cut_btn = tk.Button(
            self,
            text="CUT",
            bg=VMixColors.BTN_CUT,
            fg=VMixColors.TEXT,
            font=("Segoe UI", 10, "bold"),
            bd=0,
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground=VMixColors.BTN_CUT_HOVER,
            activeforeground=VMixColors.TEXT,
            command=on_cut,
        )
        self.cut_btn.pack(side="left", padx=4, expand=True)
        
        self.fade_btn = tk.Button(
            self,
            text="FADE",
            bg=VMixColors.BTN_FADE,
            fg=VMixColors.TEXT,
            font=("Segoe UI", 10, "bold"),
            bd=0,
            relief="flat",
            padx=20,
            pady=10,
            cursor="hand2",
            activebackground=VMixColors.BTN_FADE_HOVER,
            activeforeground=VMixColors.TEXT,
            command=on_fade,
        )
        self.fade_btn.pack(side="right", padx=4, expand=True)


# ============================================================
# VMix Source Grid — сетка источников с мини-превью
# ============================================================

class VMixSourceGrid(tk.Frame):
    """Сетка NDI источников с мини-превью в стиле vMix."""
    
    def __init__(self, parent, on_select=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.on_select = on_select
        self.selected = None
        self.items = {}
        self.sources = {}  # name -> (info, mini_frame)
        
        # Заголовок
        self.header = tk.Frame(self, bg=VMixColors.BORDER, padx=8, pady=6)
        self.header.pack(fill="x")
        
        tk.Label(
            self.header,
            text="📡 NDI Источники",
            bg=VMixColors.BORDER,
            fg="#00aa44",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        
        # Сетка источников (горизонтальная)
        self.grid_frame = tk.Frame(
            self,
            bg=VMixColors.BORDER,
            highlightbackground=VMixColors.BORDER,
            highlightthickness=1,
        )
        self.grid_frame.pack(fill="x", padx=4, pady=4)
        
        self.source_frames = {}  # name -> frame
    
    def add_source(self, name, info, is_program=False, is_preview=False):
        """Добавляет источник в сетку с мини-превью."""
        short = info.get("short_name", name.split(".")[-1])
        
        # Карточка источника
        card = tk.Frame(
            self.grid_frame,
            bg=VMixColors.SOURCE_BG,
            bd=2,
            relief="solid",
            highlightbackground=VMixColors.IDLE,
            highlightthickness=1,
        )
        card.pack(side="left", padx=4, pady=2)
        
        # Мини-превью (canvas для видео)
        mini_canvas = tk.Canvas(
            card,
            width=160,
            height=90,
            bg=VMixColors.MONITOR_BG,
            highlightthickness=0,
        )
        mini_canvas.pack(fill="x", padx=2, pady=2)
        
        # Надпись "Нет сигнала"
        mini_canvas.create_text(
            80, 45,
            text="Нет сигнала",
            fill=VMixColors.TEXT_DIM,
            font=("Segoe UI", 8),
        )
        
        # Название
        name_label = tk.Label(
            card,
            text=short,
            bg=VMixColors.SOURCE_BG,
            fg=VMixColors.TEXT,
            font=("Segoe UI", 8),
            padx=4,
            pady=2,
        )
        name_label.pack(fill="x")
        
        # Кнопки PGM/PVS
        btn_frame = tk.Frame(card, bg=VMixColors.SOURCE_BG)
        btn_frame.pack(fill="x", padx=2, pady=2)
        
        pgm_color = VMixColors.PROGRAM if is_program else "#3a3a3a"
        pvs_color = VMixColors.PREVIEW if is_preview else "#3a3a3a"
        
        pgm_btn = tk.Button(
            btn_frame, text="PGM", bg=pgm_color, fg=VMixColors.TEXT,
            font=("Segoe UI", 7, "bold"), bd=0, relief="flat",
            padx=4, pady=1, cursor="hand2",
            command=lambda n=name: self.on_pgm(n),
        )
        pgm_btn.pack(side="left", padx=1)
        pgm_btn.bind("<Button-1>", lambda e, n=name: self.on_pgm(n))
        
        pvs_btn = tk.Button(
            btn_frame, text="PVS", bg=pvs_color, fg=VMixColors.TEXT,
            font=("Segoe UI", 7, "bold"), bd=0, relief="flat",
            padx=4, pady=1, cursor="hand2",
            command=lambda n=name: self.on_pvs(n),
        )
        pvs_btn.pack(side="right", padx=1)
        pvs_btn.bind("<Button-1>", lambda e, n=name: self.on_pvs(n))
        
        # Сохраняем ссылки
        card.configure(
            highlightbackground=VMixColors.PROGRAM if is_program else (VMixColors.PREVIEW if is_preview else VMixColors.IDLE),
        )
        
        self.source_frames[name] = {
            "card": card,
            "canvas": mini_canvas,
            "name_label": name_label,
        }
        self.sources[name] = (info, mini_canvas)
        
        # Кликабельная карточка
        card.bind("<Button-1>", lambda e, n=name: self.on_source_selected(n))
    
    def update_preview(self, name, img):
        """Обновляет мини-превью источника."""
        if name not in self.source_frames:
            return
        
        frame_data = self.source_frames[name]
        mini_canvas = frame_data["canvas"]
        
        try:
            from PIL import Image
            # Масштабируем до 160x90
            ratio = min(160 / img.width, 90 / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            resized = img.resize(new_size, Image.LANCZOS)
            
            import base64
            import io
            buf = io.BytesIO()
            resized.save(buf, format='PNG')
            png_data = buf.getvalue()
            b64_data = base64.b64encode(png_data).decode('ascii')
            photo = tk.PhotoImage(data=b64_data)
            
            mini_canvas.delete("all")
            mini_canvas.create_image(80, 45, image=photo, anchor="center")
            mini_canvas.photo = photo  # Keep reference
        except Exception:
            pass
    
    def remove_source(self, name):
        if name in self.source_frames:
            self.source_frames[name]["card"].destroy()
            del self.source_frames[name]
            del self.sources[name]
    
    def on_source_selected(self, name):
        if self.on_select:
            self.on_select(name)
    
    def on_pgm(self, name):
        if self.on_select:
            self.on_select(name, as_program=True)
    
    def on_pvs(self, name):
        if self.on_select:
            self.on_select(name, as_preview=True)
    
    def update_sources(self, sources, program_source=None, preview_source=None):
        """Обновляет сетку источников."""
        current = set(sources.keys())
        existing = set(self.source_frames.keys())
        
        # Удаляем исчезнувшие
        for name in existing - current:
            self.remove_source(name)
        
        # Добавляем новые
        for name, info in sources.items():
            if name not in self.source_frames:
                is_pgm = (name == program_source)
                is_pvs = (name == preview_source)
                self.add_source(name, info, is_program=is_pgm, is_preview=is_pvs)
        
        self.sources = dict(sources)
    
    def set_program_highlight(self, name):
        for n, frame_data in self.source_frames.items():
            card = frame_data["card"]
            if n == name:
                card.configure(highlightbackground=VMixColors.PROGRAM)
            else:
                card.configure(highlightbackground=VMixColors.IDLE)


# ============================================================
# VMix Toolbar
# ============================================================

class VMixToolbar(tk.Frame):
    def __init__(self, parent, mode="LIVE", **kwargs):
        super().__init__(parent, bg=VMixColors.TOOLBAR_BG, **kwargs)
        
        tk.Label(
            self,
            text="🎛️ NDI Broadcast Panel (vMix Style)",
            bg=VMixColors.TOOLBAR_BG,
            fg="#00aa44",
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left", padx=12, pady=8)
        
        mode_color = "#00aa44" if mode == "LIVE" else "#ff9900"
        mode_text = "LIVE" if mode == "LIVE" else "DEMO"
        tk.Label(
            self,
            text=f"● {mode_text}",
            bg=mode_color,
            fg=VMixColors.TEXT,
            font=("Segoe UI", 8, "bold"),
            padx=6,
            pady=2,
            bd=1,
            relief="solid",
        ).pack(side="right", padx=8)


# ============================================================
# VMix Status Bar
# ============================================================

class VMixStatusBar(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=VMixColors.PROGRAM, **kwargs)
        
        self.status_label = tk.Label(
            self,
            text="Готово",
            bg=VMixColors.PROGRAM,
            fg=VMixColors.TEXT,
            font=("Segoe UI", 8),
            padx=8,
            pady=4,
        )
        self.status_label.pack(fill="x")
    
    def set_status(self, text):
        self.status_label.configure(text=text)
    
    def set_fifine_status(self, info: dict):
        """Обновляет статус FIFINE D6 контроллера."""
        if not info or not info.get("available"):
            fifine_text = "🎛️ FIFINE: Не подключён"
            self.configure(bg=VMixColors.BG_DARK)
        else:
            port = info.get("port", "unknown")
            fifine_text = f"🎛️ FIFINE D6: {port}"
            self.configure(bg=VMixColors.PREVIEW)
        
        full_text = f"{fifine_text} | {self.status_label.cget('text')}"
        self.status_label.configure(text=full_text)
