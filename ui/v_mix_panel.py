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
        
        # Связываем resize — видео всегда центрируется
        self.bind("<Configure>", self._on_resize)
        
        # Фон панели (прозрачный для отладки)
        self.create_rectangle(0, 0, self.width, self.height, fill="", 
                             width=0, tags="bg")
        
        # Рамка с цветом статуса (4 тонкие полосы по краям, не перекрывает видео)
        color = ModernColors.BG_PROGRAM if mode == "program" else ModernColors.BG_PREVIEW
        border = 4
        self.create_rectangle(0, 0, self.width, border, fill=color, width=0, tags="border")       # верх
        self.create_rectangle(0, self.height - border, self.width, self.height, fill=color, width=0, tags="border")  # низ
        self.create_rectangle(0, 0, border, self.height, fill=color, width=0, tags="border")       # лево
        self.create_rectangle(self.width - border, 0, self.width, self.height, fill=color, width=0, tags="border")   # право
        
        # Заголовок
        self.title_text = self.create_text(self.width//2, 25, text=title, fill=ModernColors.TEXT_WHITE, 
                        font=("Segoe UI", 12, "bold"), tags="title")
        
        # Индикатор статуса (как oval item)
        self.status_color = color
        self._status_item_id = self.create_oval(self.width - 40, 15, self.width - 20, 35, fill=color, 
                        tags="status")
        self.status_indicator = StatusIndicator(self, self._status_item_id)
        
        # Плейсхолдер для видео (будет удалён при отображении видео)
        self._placeholder_item = self.create_rectangle(100, 80, 540, 300, fill=ModernColors.BG_BG, 
                                                width=0, tags="placeholder")
        self._placeholder_text = self.create_text(320, 200, text="Нет сигнала", fill=ModernColors.TEXT_MUTED, 
                        font=("Segoe UI", 14), tags="placeholder")
        
        # TEST: красный прямоугольник для проверки canvas
        self.create_rectangle(100, 50, 200, 150, fill="red", tags="test_red")
    
    def _on_resize(self, event):
        """При изменении размера окна — пересчитываем позицию и размер видео."""
        if not hasattr(self, 'video_pil') or self.video_pil is None:
            return
        cw, ch = event.width, event.height
        # Сохраняем соотношение сторон 16:9
        ratio = 16 / 9
        if cw / ch > ratio:
            new_w = int(ch * ratio)
            new_h = ch
            x = (cw - new_w) // 2
            y = 0
        else:
            new_w = cw
            new_h = int(cw / ratio)
            x = 0
            y = (ch - new_h) // 2
        # Удаляем старое изображение
        if hasattr(self, 'video_item') and self.video_item:
            self.delete(self.video_item)
        # Масштабируем оригинал PIL и рисуем заново
        img = self.video_pil
        scaled = img.resize((new_w, new_h), Image.LANCZOS)
        self.video_photo = ImageTk.PhotoImage(scaled)
        self.video_item = self.create_image(x, y, image=self.video_photo, tags="video")
        self.update_idletasks()
    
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
            
            # Масштабируем видео для заполнения области
            max_w = self.width - 20  # Отступы по бокам
            max_h = self.height - 60  # Отступы сверху и снизу
            
            # Сохраняем соотношение сторон
            img_ratio = img.width / img.height
            if img_ratio > 1:  # Горизонтальное
                new_w = min(img.width, max_w)
                new_h = int(new_w / img_ratio)
            else:  # Вертикальное
                new_h = min(img.height, max_h)
                new_w = int(new_h * img_ratio)
            
            # Если изображение слишком высокое — пересчитываем по max_h
            if new_h > max_h and new_w > max_w:
                new_h = max_h
                new_w = int(new_h * img_ratio)
            
            img = img.resize((new_w, new_h), Image.LANCZOS)
            
            # Вычисляем позицию для центрирования
            x = (self.width - new_w) // 2
            y = 30 + (max_h - new_h) // 2
            
            # Храним PhotoImage отдельно — иначе GC уничтожит его!
            # И оригинал PIL для ресайза при изменении окна
            self.video_pil = img
            self.video_photo = ImageTk.PhotoImage(img)
            # Сохраняем canvas item ID для удаления следующего кадра
            self.video_item = self.create_image(x, y, image=self.video_photo, tags="video")
            
            # TEST: Нарисуем красный прямоугольник поверх видео для отладки
            self.create_rectangle(x, y, x + new_w, y + new_h, outline="red", width=2, tags="debug_box")
            
            # Принудительно обновляем canvas
            self.update_idletasks()
            self.update()
            
            # Debug: выводим информацию о кадре (в stderr чтобы не мешало)
            import sys
            print(f"FRAME: {self.mode} img={img.width}x{img.height} mode={img.mode} "
                  f"displayed={new_w}x{new_h}@({x},{y}) canvas={self.width}x{self.height}", 
                  file=sys.stderr, flush=True)
            
        except Exception as e:
            print(f"Monitor error: {e}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc()
    
    def set_source_name(self, name):
        """Устанавливает имя источника."""
        if name:
            if hasattr(self, 'source_name_text'):
                self.delete(self.source_name_text)
            self.source_name_text = self.create_text(self.width//2, self.height - 30, text=name.split('.')[-1], 
                           fill=ModernColors.TEXT_GRAY, font=("Segoe UI", 10), 
                           tags="source_name")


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
