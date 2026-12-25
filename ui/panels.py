"""
UI Панели — основные компоненты интерфейса.
"""

import base64
import io
import tkinter as tk
from tkinter import ttk
from config import Theme
from ui.widgets import SourceItemWidget

# Импортируем PIL на уровне модуля для _create_placeholder
try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None
    ImageDraw = None


# ============================================================
# Список источников
# ============================================================

class SourceListFrame(ttk.Frame):
    """Левая панель — список NDI источников."""

    def __init__(self, parent, on_source_select=None, **kwargs):
        self.on_source_select = on_source_select
        super().__init__(parent, **kwargs)
        self.selected_source = None
        self._setup_ui()

    def _setup_ui(self):
        header = tk.Frame(self, bg=Theme.BG_LIGHT, padx=10, pady=8)
        header.pack(fill="x", padx=2, pady=2)

        tk.Label(
            header,
            text="📡 NDI Источники",
            bg=Theme.BG_LIGHT,
            fg=Theme.SUCCESS,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")

        self.refresh_btn = ttk.Button(
            header, text="🔄", width=3,
            command=self._on_refresh,
        )
        self.refresh_btn.pack(side="right")

        self.canvas = tk.Canvas(self, bg=Theme.BG_MID, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable = tk.Frame(self.canvas, bg=Theme.BG_MID)

        self.scrollable.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )

        self.canvas.create_window((0, 0), window=self.scrollable, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.items = {}

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_refresh(self):
        pass

    def update_sources(self, sources):
        """Обновляет список источников."""
        current_names = set(sources.keys())
        existing_names = set(self.items.keys())

        for name, info in sources.items():
            if name not in self.items:
                widget = SourceItemWidget(
                    self.scrollable,
                    info,
                    name,
                    on_select=self._on_source_select,
                    on_mute=self._on_mute,
                    on_preview=self._on_preview,
                )
                self.items[name] = widget
                widget.pack(fill="x", pady=1)

        for name in existing_names - current_names:
            if name in self.items:
                self.items[name].destroy()
                del self.items[name]

        for name, info in sources.items():
            if name in self.items:
                self.items[name].info = info
                self.items[name].name_label.configure(text=info.get("short_name", name))

    def _on_source_select(self, name):
        self.selected_source = name
        for n, widget in self.items.items():
            widget.set_selected(n == name)
        if self.on_source_select:
            self.on_source_select(name)

    def _on_mute(self, name, muted):
        pass

    def _on_preview(self, name):
        if self.selected_source == name:
            self.selected_source = None
        else:
            self.selected_source = name
        if self.on_source_select:
            self.on_source_select(name)


# ============================================================
# Окно предпросмотра
# ============================================================

class VideoPreviewFrame(ttk.Frame):
    """Правая верхняя панель — предпросмотр видео."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.current_source = None
        self.photo = None
        self.manager = None
        self._setup_ui()

    def _setup_ui(self):
        header = tk.Frame(self, bg=Theme.BG_LIGHT, padx=10, pady=8)
        header.pack(fill="x", padx=2, pady=2)

        tk.Label(
            header,
            text="📺 Предпросмотр",
            bg=Theme.BG_LIGHT,
            fg=Theme.ACCENT,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")

        self.source_label = tk.Label(
            header,
            text="—",
            bg=Theme.BG_LIGHT,
            fg=Theme.TEXT_SECONDARY,
            font=("Segoe UI", 9),
        )
        self.source_label.pack(side="right")

        self.video_canvas = tk.Canvas(
            self,
            bg=Theme.VIDEO_BG,
            highlightthickness=0,
            width=640,
            height=360,
        )
        self.video_canvas.pack(fill="both", expand=True, padx=4, pady=4)

        # Заполнитель
        try:
            if Image is None:
                raise ImportError("PIL не доступен")
            placeholder = self._create_placeholder(640, 360)
            self.photo = pil_to_photo(placeholder)
            if self.photo:
                self.video_canvas.create_image(320, 180, image=self.photo, anchor="center")
            else:
                self.video_canvas.create_text(320, 180, text="Нет PIL", fill=Theme.TEXT_SECONDARY)
        except Exception as e:
            print(f"VideoPreviewFrame init error: {e}")
            self.video_canvas.create_text(320, 180, text="Нет PIL", fill=Theme.TEXT_SECONDARY)

        info_frame = tk.Frame(self, bg=Theme.BG_MID, padx=10, pady=8)
        info_frame.pack(fill="x", padx=2, pady=2)

        self.info_label = tk.Label(
            info_frame,
            text="Выберите источник для предпросмотра",
            bg=Theme.BG_MID,
            fg=Theme.TEXT_SECONDARY,
            font=("Segoe UI", 9),
        )
        self.info_label.pack(fill="x")

    def _create_placeholder(self, width, height):
        """Создаёт заглушку для окна видео."""
        img = Image.new("RGBA", (width, height), (10, 10, 26))
        draw = ImageDraw.Draw(img)
        cx, cy = width // 2, height // 2

        draw.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(14, 14, 30), outline=Theme.SUCCESS, width=3)
        draw.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(14, 14, 30), outline=Theme.SUCCESS, width=2)
        draw.polygon([cx + 10, cy - 15, cx + 30, cy - 15, cx + 30, cy + 15, cx + 10, cy + 15], fill=Theme.SUCCESS)
        draw.text((cx - 70, cy + 55), "Нет сигнала NDI", fill=Theme.TEXT_SECONDARY)
        return img

    def update_frame(self, img):
        """Обновляет видео-кадр."""
        if img is None:
            return
        try:
            if Image is None:
                return
            max_w, max_h = 640, 360
            ratio = min(max_w / img.width, max_h / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            resized = img.resize(new_size, Image.LANCZOS)
            self.photo = pil_to_photo(resized)
            self.video_canvas.delete("all")
            if self.photo:
                self.video_canvas.create_image(320, 180, image=self.photo, anchor="center")
        except Exception:
            pass

    def set_source(self, source_name):
        self.current_source = source_name
        short = source_name.split(".")[-1] if source_name else "—"
        self.source_label.configure(text=short)

    def set_info(self, text):
        self.info_label.configure(text=text)

    def start_update_loop(self, manager):
        """Запускает цикл обновления кадров."""
        self.manager = manager

        def update():
            if self.current_source:
                frame = self.manager.get_frame(self.current_source)
                if frame:
                    self.update_frame(frame)
            self.after(33, update)

        update()


def pil_to_photo(img):
    """Конвертирует PIL Image в PhotoImage (PNG через base64)."""
    try:
        import base64
        import io
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        png_data = buf.getvalue()
        b64_data = base64.b64encode(png_data).decode('ascii')
        return tk.PhotoImage(data=b64_data)
    except Exception:
        return None


# ============================================================
# Панель управления
# ============================================================

class ControlBarFrame(ttk.Frame):
    """Правая нижняя панель — управление громкостью."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.volume = 100
        self.muted = False
        self._setup_ui()

    def _setup_ui(self):
        frame = tk.Frame(self, bg=Theme.BG_MID, padx=10, pady=10)
        frame.pack(fill="x")

        tk.Label(
            frame,
            text="🔊 Громкость:",
            bg=Theme.BG_MID,
            fg=Theme.TEXT_SECONDARY,
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 10))

        self.volume_scale = tk.Scale(
            frame, from_=0, to=100, orient="horizontal",
            length=200, bg=Theme.BG_LIGHT, fg=Theme.TEXT_PRIMARY,
            troughcolor=Theme.BORDER, highlightthickness=0,
            font=("Segoe UI", 9),
            command=self._on_volume,
        )
        self.volume_scale.set(100)
        self.volume_scale.pack(side="left", padx=5)

        self.volume_label = tk.Label(
            frame,
            text="100%",
            bg=Theme.BG_MID,
            fg=Theme.SUCCESS,
            font=("Segoe UI", 9, "bold"),
        )
        self.volume_label.pack(side="left", padx=5)

        btn_frame = tk.Frame(frame, bg=Theme.BG_MID)
        btn_frame.pack(side="right")

        self.mute_btn = tk.Button(
            btn_frame, text="🔇 Mute", bg=Theme.BG_LIGHT,
            fg=Theme.ACCENT, borderwidth=0, cursor="hand2",
            padx=10, pady=5, font=("Segoe UI", 9),
            command=self._toggle_mute,
        )
        self.mute_btn.pack(side="left", padx=5)

        self.stop_btn = tk.Button(
            btn_frame, text="⏹ Stop", bg=Theme.BG_LIGHT,
            fg=Theme.ACCENT, borderwidth=0, cursor="hand2",
            padx=10, pady=5, font=("Segoe UI", 9),
            command=self._stop_preview,
        )
        self.stop_btn.pack(side="left", padx=5)

    def _on_volume(self, value):
        self.volume = int(value)
        self.volume_label.configure(text=f"{self.volume}%")

    def _toggle_mute(self):
        self.muted = not self.muted
        self.mute_btn.configure(text="🔇 Muted" if self.muted else "🔇 Mute")

    def _stop_preview(self):
        pass


# ============================================================
# Строка статуса
# ============================================================

class StatusFrame(ttk.Frame):
    """Нижняя строка статуса."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self._setup_ui()

    def _setup_ui(self):
        frame = tk.Frame(self, bg=Theme.BG_DARK, padx=10, pady=4)
        frame.pack(fill="x")

        self.status_label = tk.Label(
            frame,
            text="● Ожидание NDI источников...",
            bg=Theme.BG_DARK,
            fg=Theme.TEXT_SECONDARY,
            font=("Segoe UI", 9),
        )
        self.status_label.pack(side="left")

        self.clock_label = tk.Label(
            frame,
            text="",
            bg=Theme.BG_DARK,
            fg=Theme.TEXT_SECONDARY,
            font=("Segoe UI", 9),
        )
        self.clock_label.pack(side="right")

    def set_status(self, text):
        self.status_label.configure(text=f"● {text}")

    def update_clock(self):
        from datetime import datetime
        self.clock_label.configure(text=datetime.now().strftime("%H:%M:%S"))
        self.after(1000, self.update_clock)
