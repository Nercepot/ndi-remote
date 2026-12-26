"""
NDI Remote Panel — Современный минималистичный дизайн.
"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import sys


class ModernColors:
    """Цвета современного UI."""
    BG_BG         = "#0F172A"
    BG_PRIMARY    = "#0F172A"
    BG_SECONDARY  = "#1E293B"
    BG_PANEL      = "#1E293B"
    BG_CARD       = "#334155"
    BG_BUTTON     = "#3B82F6"
    BG_BUTTON_HOVER = "#60A5FA"
    BG_PROGRAM    = "#DC2626"
    BG_PREVIEW    = "#F59E0B"
    BG_ACTIVE     = "#10B981"
    TEXT_WHITE    = "#F8FAFC"
    TEXT_PRIMARY  = "#F8FAFC"
    TEXT_GRAY     = "#94A3B8"
    TEXT_SECONDARY= "#94A3B8"
    TEXT_MUTED    = "#64748B"
    BORDER        = "#475569"
    SHADOW        = "#000000"
    PROGRAM       = "#DC2626"
    PREVIEW       = "#F59E0B"
    SUCCESS       = "#10B981"
    WARNING       = "#F59E0B"
    ERROR         = "#EF4444"
    
    @staticmethod
    def round_rect(canvas, x, y, w, h, r=12, fill="#1E293B"):
        """Рисует закруглённый прямоугольник."""
        canvas.create_rectangle(x, y + r, x + w, y + h - r, fill=fill)
        canvas.create_rectangle(x, y, x + w, y + r, fill=fill)
        canvas.create_rectangle(x, y + h - r, x + w, y + h, fill=fill)
        canvas.create_oval(x, y, x + r*2, y + r*2, fill=fill)
        canvas.create_oval(x + w - r*2, y, x + w, y + r*2, fill=fill)
        canvas.create_oval(x, y + h - r*2, x + r*2, y + h, fill=fill)
        canvas.create_oval(x + w - r*2, y + h - r*2, x + w, y + h, fill=fill)


class StatusIndicator:
    """Обёртка для status_indicator (canvas item ID)."""
    def __init__(self, canvas, item_id):
        self.canvas = canvas
        self.item_id = item_id
    
    def configure(self, **kwargs):
        if 'bg' in kwargs:
            self.canvas.itemconfig(self.item_id, fill=kwargs['bg'])


class ModernMonitor(tk.Canvas):
    """Современный монитор (Program/Preview)."""
    
    def __init__(self, parent, title="MONITOR", mode="program", accelerator=None):
        super().__init__(parent, bg=ModernColors.BG_BG, highlightthickness=0)
        self.mode = mode
        self.title = title
        self.accelerator = accelerator
        self.width = 640
        self.height = 360
        self.frame = None
        self.video_photo = None
        self.video_pil = None  # оригинал PIL для ресайза
        self.video_item = None
        self._placeholder_item = None
        self._placeholder_text = None
        
        # Связываем resize — видео и рамка всегда подстраиваются под размер
        self.bind("<Configure>", self._on_resize)
        
        self._source_name = None
        self.status_color = (ModernColors.BG_PROGRAM if mode == "program"
                             else ModernColors.BG_PREVIEW)
        self._draw_chrome()
    
    def _draw_chrome(self):
        """Перерисовывает рамку, заголовок, статус и плейсхолдер под текущий размер."""
        for tag in ("bg", "border", "title", "status", "placeholder", "source_name"):
            self.delete(tag)
        w, h = self.width, self.height
        if w <= 0 or h <= 0:
            return
        color = self.status_color
        
        # Фон панели (прозрачный для отладки)
        self.create_rectangle(0, 0, w, h, fill="", width=0, tags="bg")
        
        # Рамка с цветом статуса (4 тонкие полосы по краям, не перекрывает видео)
        border = 4
        self.create_rectangle(0, 0, w, border, fill=color, width=0, tags="border")       # верх
        self.create_rectangle(0, h - border, w, h, fill=color, width=0, tags="border")  # низ
        self.create_rectangle(0, 0, border, h, fill=color, width=0, tags="border")       # лево
        self.create_rectangle(w - border, 0, w, h, fill=color, width=0, tags="border")   # право
        
        # Заголовок
        self.title_text = self.create_text(w // 2, 25, text=self.title, fill=ModernColors.TEXT_WHITE,
                        font=("Segoe UI", 12, "bold"), tags="title")
        
        # Индикатор статуса (как oval item)
        self._status_item_id = self.create_oval(w - 40, 15, w - 20, 35, fill=color,
                        tags="status")
        self.status_indicator = StatusIndicator(self, self._status_item_id)
        
        # Плейсхолдер "Нет сигнала" — только если видео ещё не показано
        if self.video_pil is None:
            px0, py0 = int(w * 0.15), 80
            px1, py1 = int(w * 0.85), max(h - 40, py0 + 10)
            self._placeholder_item = self.create_rectangle(px0, py0, px1, py1,
                                    fill=ModernColors.BG_BG, width=0, tags="placeholder")
            self._placeholder_text = self.create_text(w // 2, (py0 + py1) // 2,
                                    text="Нет сигнала", fill=ModernColors.TEXT_MUTED,
                                    font=("Segoe UI", 14), tags="placeholder")
        
        # Имя источника (если задано)
        if getattr(self, '_source_name', None):
            self.source_name_text = self.create_text(w // 2, h - 30,
                                    text=self._source_name.split('.')[-1],
                                    fill=ModernColors.TEXT_GRAY, font=("Segoe UI", 10),
                                    tags="source_name")
    
    def _on_resize(self, event):
        """При изменении размера окна — пересчитываем рамку, плейсхолдер и видео."""
        self.width = event.width
        self.height = event.height
        self._draw_chrome()
        if self.video_pil is not None:
            self._draw_video()

    def _draw_video(self):
        """Масштабирует оригинальный PIL-кадр и рисует его по центру канваса."""
        if self.video_pil is None or self.width <= 0 or self.height <= 0:
            return
        # Удаляем старое изображение
        if getattr(self, 'video_item', None):
            self.delete(self.video_item)
        # Вписываем кадр в актуальный размер канваса (contain, с полями под заголовок)
        avail_w = max(self.width - 16, 1)
        avail_h = max(self.height - 60, 1)
        iw, ih = self.video_pil.size
        scale = min(avail_w / iw, avail_h / ih)
        new_w = max(int(iw * scale), 1)
        new_h = max(int(ih * scale), 1)
        x = (self.width - new_w) // 2
        y = 40 + (avail_h - new_h) // 2
        scaled = self.video_pil.resize((new_w, new_h), Image.LANCZOS)
        self.video_photo = ImageTk.PhotoImage(scaled)
        # anchor="nw" — координаты (x, y) трактуются как левый верхний угол
        self.video_item = self.create_image(x, y, image=self.video_photo,
                                            tags="video", anchor="nw")
    
    def set_frame(self, img):
        """Устанавливает кадр видео."""
        try:
            # Проверяем тип кадра
            if not isinstance(img, Image.Image):
                if hasattr(img, '__array__'):
                    try:
                        import numpy as np
                        if isinstance(img, np.ndarray):
                            img = Image.fromarray(img)
                    except Exception:
                        return
                else:
                    return
            
            # Удаляем старое видео (по canvas item ID) и плейсхолдер
            if hasattr(self, 'video_item'):
                self.delete(self.video_item)
            self.video_pil = None  # освобождаем старый PIL
            if hasattr(self, '_placeholder_item'):
                self.delete(self._placeholder_item)
            if hasattr(self, '_placeholder_text'):
                self.delete(self._placeholder_text)
            
            # Храним оригинал PIL — он масштабируется под актуальный размер
            # канваса в _draw_video (и при ресайзе окна, и при каждом кадре)
            original = img
            self.video_pil = original
            self._draw_video()
            
            # Принудительно обновляем canvas
            self.update_idletasks()
            
        except Exception as e:
            print(f"Monitor error: {e}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc()
    
    def set_source_name(self, name):
        """Устанавливает имя источника."""
        self._source_name = name
        if getattr(self, 'source_name_text', None):
            self.delete(self.source_name_text)
            self.source_name_text = None
        if name and self.width > 0 and self.height > 0:
            self.source_name_text = self.create_text(self.width // 2, self.height - 30,
                                   text=name.split('.')[-1], fill=ModernColors.TEXT_GRAY,
                                   font=("Segoe UI", 10), tags="source_name")


class ModernToolbar(tk.Frame):
    """Современная панель инструментов."""
    
    def __init__(self, parent, mode="LIVE"):
        super().__init__(parent, bg=ModernColors.BG_PANEL)
        
        # Лого и название
        self.logo = tk.Label(self, text="NDI Remote", bg=ModernColors.BG_PANEL, 
                            fg=ModernColors.TEXT_WHITE, font=("Segoe UI", 16, "bold"))
        self.logo.pack(side="left", padx=(20, 10), pady=10)
        
        # Режим
        mode_color = ModernColors.SUCCESS if mode == "LIVE" else ModernColors.WARNING
        self.mode_label = tk.Label(self, text=f"● {mode}", bg=ModernColors.BG_PANEL, 
                                   fg=mode_color, font=("Segoe UI", 10))
        self.mode_label.pack(side="left", padx=10, pady=10)
        
        # Spacer
        tk.Frame(self, bg=ModernColors.BG_PANEL).pack(expand=True)
        
        # Кнопка настроек
        self.settings_btn = tk.Button(self, text="⚙", bg=ModernColors.BG_CARD, 
                                     fg=ModernColors.TEXT_WHITE, bd=0, 
                                     font=("Segoe UI", 12))
        self.settings_btn.pack(side="right", padx=20, pady=10)


class ModernButtons(tk.Frame):
    """Современные кнопки управления."""
    
    def __init__(self, parent, on_cut, on_fade):
        super().__init__(parent, bg=ModernColors.BG_PANEL)
        
        # Контейнер для кнопок
        btn_container = tk.Frame(self, bg=ModernColors.BG_PANEL)
        btn_container.pack(expand=True)
        
        # CUT кнопка
        self.cut_btn = tk.Button(btn_container, text="CUT", bg=ModernColors.ERROR, 
                                fg=ModernColors.TEXT_WHITE, font=("Segoe UI", 14, "bold"), 
                                bd=0, padx=30, pady=10, command=on_cut)
        self.cut_btn.pack(side="left", padx=5)
        
        # FADE кнопка
        self.fade_btn = tk.Button(btn_container, text="FADE", bg=ModernColors.WARNING, 
                                 fg=ModernColors.BG_BG, font=("Segoe UI", 14, "bold"), 
                                 bd=0, padx=30, pady=10, command=on_fade)
        self.fade_btn.pack(side="left", padx=5)


class ModernSourceGrid(tk.Frame):
    """Современная сетка источников."""
    
    def __init__(self, parent, on_select):
        super().__init__(parent, bg=ModernColors.BG_BG)
        self.on_select = on_select
        self.program_source = None
        
        # Контейнер для источников
        self.container = tk.Frame(self, bg=ModernColors.BG_BG)
        self.container.pack(fill="x", padx=10, pady=5)
        
        # Создаём кнопки для источников
        self.buttons = {}
    
    def update_sources(self, sources, program_source=None, preview_source=None):
        """Обновляет список источников."""
        # Очищаем старые кнопки
        for btn in self.buttons.values():
            btn.destroy()
        self.buttons.clear()
        
        if not sources:
            return
        
        # Создаём новые кнопки
        for i, (name, info) in enumerate(sources.items()):
            # Определяем цвет
            bg = ModernColors.BG_CARD
            fg = ModernColors.TEXT_WHITE
            
            if name == program_source:
                bg = ModernColors.BG_PROGRAM
                fg = ModernColors.TEXT_WHITE
            elif name == preview_source:
                bg = ModernColors.BG_PREVIEW
                fg = ModernColors.BG_BG
            
            # Создаём кнопку
            btn = tk.Button(self.container, text=name.split('.')[-1], 
                          bg=bg, fg=fg, font=("Segoe UI", 10), bd=0,
                          padx=15, pady=8, 
                          command=lambda n=name: self.on_select(n))
            btn.pack(side="left", padx=3)
            self.buttons[name] = btn
        
        self.program_source = program_source
    
    def set_program_highlight(self, source_name):
        """Подсвечивает активный источник в Program."""
        if source_name and source_name in self.buttons:
            btn = self.buttons[source_name]
            btn.configure(bg=ModernColors.BG_PROGRAM, fg=ModernColors.TEXT_WHITE)
    
    def update_preview(self, source_name, frame):
        """Обновляет мини-превью для источника."""
        # Для простоты — просто обновляем кнопку
        if source_name and source_name in self.buttons:
            pass  # Мини-превью можно добавить позже


class ModernStatusBar(tk.Frame):
    """Современная строка состояния."""
    
    def __init__(self, parent):
        super().__init__(parent, bg=ModernColors.BG_PANEL)
        self.label = tk.Label(self, text="Готов", bg=ModernColors.BG_PANEL, 
                             fg=ModernColors.TEXT_GRAY, font=("Segoe UI", 9))
        self.label.pack(side="left", padx=10, pady=5)
    
    def set_status(self, text):
        """Устанавливает статус."""
        self.label.configure(text=text)
    
    def set_fifine_status(self, info):
        """Устанавливает статус FIFINE (устаревший метод)."""
        # Игнорируем для простоты
        pass


class VMixMonitor(ModernMonitor):
    """Бэндфорд для совместимости."""
    pass


class VMixToolbar(ModernToolbar):
    """Бэндфорд для совместимости."""
    pass


class VMixButtons(ModernButtons):
    """Бэндфорд для совместимости."""
    pass


class VMixSourceGrid(ModernSourceGrid):
    """Бэндфорд для совместимости."""
    pass


class VMixStatusBar(ModernStatusBar):
    """Бэндфорд для совместимости."""
    pass


class VMixColors(ModernColors):
    """Бэндфорд для совместимости."""
    pass
