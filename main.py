#!/usr/bin/env python3
"""
NDI Virtual Remote Control Panel
=================================
Виртуальный пульт для управления NDI-источниками в сети.

Режимы работы:
  • DEMO — работает без NDI Runtime (демонстрация интерфейса)
  • LIVE  — требует установленный NDI Runtime (реальная работа)

Требования для LIVE режима:
  1. NDI Runtime: https://www.newtek.com/ndi/tools/
  2. Pillow: pip install Pillow
"""

import sys
import os

# Устанавливаем UTF-8 для вывода
if sys.platform == "win32":
    import locale
    locale.setlocale(locale.LC_ALL, "Russian_Russia.UTF-8")
    import codecs
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

import ctypes
import threading
import time
import queue
from pathlib import Path
from datetime import datetime

# ============================================================
# Проверка зависимостей
# ============================================================

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    HAS_TKINTER = True
except ImportError:
    HAS_TKINTER = False

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import pyNDI5 as ndi
    HAS_PYNDI = True
except ImportError:
    try:
        import pyNDI4 as ndi
        HAS_PYNDI = True
    except ImportError:
        HAS_PYNDI = False

def check_ndi_runtime():
    """Проверяем наличие NDI Runtime."""
    paths = [
        r"C:\Program Files\NDI\NDI Runtime\ndi.dll",
        r"C:\Program Files (x86)\NDI\NDI Runtime\ndi.dll",
    ]
    for p in paths:
        if os.path.exists(p):
            return True
    return False

# Режим работы
DEMO_MODE = True
if HAS_PYNDI:
    DEMO_MODE = False
elif check_ndi_runtime():
    # Можем попробовать использовать ctypes
    DEMO_MODE = False
elif not HAS_TKINTER:
    print("ERROR: tkinter не установлен. Установите: conda install tkinter или python-tk")
    sys.exit(1)
elif not HAS_PIL:
    print("WARN: Pillow не установлен. Интерфейс запустится в DEMO режиме.")
    print("      Для полного функционала: pip install Pillow")
    print("      Для работы с NDI: pip install pyNDI5 && установите NDI Runtime")

print("=" * 50)
if DEMO_MODE:
    print("  NDI Virtual Remote Control — DEMO mode")
    if not HAS_PIL:
        print("  WARNING: PIL недоступна — ограниченная графика")
    if check_ndi_runtime():
        print("  INFO: NDI Runtime найден, но pyNDI не установлен")
        print("        Для полной работы: pip install pyNDI5")
    else:
        print("  INFO: Установите NDI Runtime:")
        print("        https://www.newtek.com/ndi/tools/")
else:
    print("  NDI Virtual Remote Control — LIVE mode")
print("=" * 50)


# ============================================================
# Цветовая схема
# ============================================================

class Theme:
    BG_DARK     = "#1a1a2e"
    BG_MID      = "#16213e"
    BG_LIGHT    = "#0f3460"
    BG_HOVER    = "#1a3a5c"
    ACCENT      = "#e94560"
    SUCCESS     = "#00d2ff"
    TEXT_PRIMARY = "#eaeaea"
    TEXT_SECONDARY = "#a0a0b0"
    BORDER      = "#2a2a4a"
    MUTE_BG     = "#ff4757"
    VIDEO_BG    = "#0a0a1a"
    CARD_BG     = "#1e1e3a"


# ============================================================
# Утилиты
# ============================================================

def create_image(width, height, draw_func):
    """Создаём изображение через PIL или Tkinter."""
    if HAS_PIL:
        return draw_func(width, height)
    return None

def pil_to_photo(img):
    """Конвертируем PIL Image в PhotoImage."""
    if not HAS_PIL:
        return None
    data = img.tobytes()
    return tk.PhotoImage(width=img.width, height=img.height, data=data, format="RGBA")


# ============================================================
# Генераторы демо-данных
# ============================================================

class DemoSource:
    """Демо-источник NDI."""
    def __init__(self, name, group="", muted=False):
        self.name = name
        self.group = group
        self.muted = muted
        self.preview_active = False

class DemoNDIManager:
    """Имитация NDI менеджера для демо-режима."""

    def __init__(self):
        self.sources = {}
        self.running = True
        self._update_thread = threading.Thread(target=self._simulate_sources, daemon=True)
        self._update_thread.start()
        self._frame_queues = {}

    def _simulate_sources(self):
        """Генерируем демо-источники."""
        while self.running:
            time.sleep(2)

    def get_sources(self):
        """Возвращаем демо-источники."""
        if not self.sources:
            self.sources = {
                "CAMERA-01": DemoSource("CAMERA-01", "Studio"),
                "CAMERA-02": DemoSource("CAMERA-02", "Studio"),
                "CAMERA-03": DemoSource("CAMERA-03", "Stage"),
                "DESKTOP-01": DemoSource("DESKTOP-01", "Share"),
                "OBS-BROWSER": DemoSource("OBS-BROWSER", "Overlay"),
                "MIC-MAIN": DemoSource("MIC-MAIN", "Audio"),
            }
        return {k: v for k, v in self.sources.items()}

    def subscribe(self, source_name):
        """Подписываемся на источник."""
        if source_name not in self._frame_queues:
            q = queue.Queue(maxsize=5)
            self._frame_queues[source_name] = q
            t = threading.Thread(target=self._simulate_video, args=(source_name, q), daemon=True)
            t.start()

    def get_frame(self, source_name):
        """Получаем демо-кадр."""
        q = self._frame_queues.get(source_name)
        if not q:
            return None
        try:
            return q.get(block=False)
        except queue.Empty:
            return None

    def _simulate_video(self, source_name, q):
        """Генерируем демо-кадр."""
        while self.running:
            if HAS_PIL:
                img = self._generate_demo_frame(source_name)
                try:
                    q.put(img, block=False)
                except queue.Full:
                    pass
            time.sleep(0.03)  # ~30 FPS

    def _generate_demo_frame(self, name):
        """Генерируем цветной тестовый паттерн."""
        if not HAS_PIL:
            return None
        img = Image.new("RGB", (640, 360), (0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Генерируем уникальный паттерн на основе имени
        seed = sum(ord(c) for c in name)
        r = (seed * 7) % 256
        g = (seed * 13) % 256
        b = (seed * 19) % 256

        # Градиентный фон
        for y in range(360):
            rr = max(0, min(255, r - int(y * 0.5)))
            gg = max(0, min(255, g - int(y * 0.3)))
            bb = max(0, min(255, b + int(y * 0.2)))
            draw.line([(0, y), (640, y)], fill=(rr, gg, bb))

        # Название источника
        short_name = name.split(".")[-1] if "." in name else name
        draw.rectangle([200, 140, 440, 220], fill=(0, 0, 0, 128))
        # Примечание: PIL для Tkinter не поддерживает прозрачность напрямую
        draw.rectangle([200, 140, 440, 220], fill=(15, 52, 96))
        draw.text((220, 170), f"📹 {short_name}", fill=(0, 210, 255),
                  font=None)
        draw.text((240, 200), "DEMO MODE", fill=(233, 69, 96), font=None)

        return img

    def unsubscribe(self, source_name):
        """Отписываемся от источника."""
        pass


# ============================================================
# Реальный NDI менеджер (если pyNDI доступен)
# ============================================================

class RealNDIManager:
    """Реальный менеджер NDI через pyNDI."""

    def __init__(self):
        self.ndi_instance = None
        self.finders = {}
        self.receivers = {}
        self.sources = {}
        self.lock = threading.Lock()
        self.running = False
        self._recv_threads = {}
        self._frame_queues = {}

    def initialize(self):
        self.ndi_instance = ndi.NDIlib().find_create()
        self.running = True
        self._start_finder()

    def shutdown(self):
        self.running = False
        time.sleep(0.5)
        for name in list(self.receivers.keys()):
            try:
                ndi.NDIlib().recv_destroy(self.receivers[name])
            except Exception:
                pass
            thr = self._recv_threads.get(name)
            if thr:
                thr.running = False
                try:
                    thr.join(timeout=2)
                except Exception:
                    pass
        for finder_name in list(self.finders.keys()):
            try:
                ndi.NDIlib().find_destroy(self.finders[finder_name])
            except Exception:
                pass
        if self.ndi_instance:
            try:
                ndi.NDIlib().find_destroy(self.ndi_instance)
            except Exception:
                pass
        self.receivers.clear()
        self.finders.clear()
        self.sources.clear()
        self._recv_threads.clear()
        self._frame_queues.clear()

    def _start_finder(self):
        self.ndi_instance = ndi.NDIlib().find_create()
        self.finders["main"] = self.ndi_instance
        self._finder_thread = NDIFinderThread(self.ndi_instance, self)
        self._finder_thread.start()

    def get_sources(self):
        with self.lock:
            return dict(self.sources)

    def subscribe(self, source_name):
        if source_name in self.receivers:
            return self.receivers[source_name]
        with self.lock:
            source = self.sources.get(source_name)
        if not source:
            return None
        try:
            recv = ndi.NDIlib().recv_create()
            self.receivers[source_name] = recv
            q = queue.Queue(maxsize=5)
            self._frame_queues[source_name] = q
            recv_thread = NDIRecvThread(recv, source_name, q, self)
            recv_thread.start()
            self._recv_threads[source_name] = recv_thread
            return recv
        except Exception as e:
            print(f"Ошибка подписки на {source_name}: {e}")
            return None

    def unsubscribe(self, source_name):
        if source_name not in self.receivers:
            return
        try:
            if source_name in self._recv_threads:
                self._recv_threads[source_name].running = False
                self._recv_threads[source_name].join(timeout=2)
        except Exception:
            pass
        try:
            ndi.NDIlib().recv_destroy(self.receivers[source_name])
        except Exception:
            pass
        del self.receivers[source_name]
        if source_name in self._frame_queues:
            q = self._frame_queues[source_name]
            while True:
                try:
                    q.get_nowait()
                except queue.Empty:
                    break
            del self._frame_queues[source_name]
        self._recv_threads.pop(source_name, None)

    def get_frame(self, source_name, timeout=0.01):
        q = self._frame_queues.get(source_name)
        if not q:
            return None
        try:
            return q.get(block=False)
        except queue.Empty:
            return None

    def update_source_info(self, source_info):
        with self.lock:
            name = source_info.Fully_qualified_name if hasattr(source_info, 'Fully_qualified_name') else source_info.pName
            self.sources[name] = {
                "name": name,
                "short_name": source_info.pShortName if hasattr(source_info, 'pShortName') else source_info.pName,
                "group": source_info.pGroups if hasattr(source_info, 'pGroups') else "",
            }


class NDIFinderThread(threading.Thread):
    def __init__(self, find_instance, manager):
        super().__init__(daemon=True)
        self.find_instance = find_instance
        self.manager = manager
        self.running = True
        self.sources = {}

    def run(self):
        while self.running:
            try:
                result = ndi.NDIlib().find_wait(5.0)
                if result.no_sources > 0:
                    for i in range(result.no_sources):
                        src = result.p_sources[i]
                        name = src.Fully_qualified_name
                        if self.sources.get(name) is not src:
                            self.sources[name] = src
                            self.manager.update_source_info(src)
            except Exception:
                pass
            if not self.running:
                break
            time.sleep(0.5)


class NDIRecvThread(threading.Thread):
    def __init__(self, recv, source_name, frame_queue, manager):
        super().__init__(daemon=True)
        self.recv = recv
        self.source_name = source_name
        self.frame_queue = frame_queue
        self.manager = manager
        self.running = True

    def run(self):
        while self.running:
            try:
                frame = ndi.NDIlib().recv_capture(self.recv, None)
                if not self.running:
                    break
                if frame and frame.type == ndi.NDIlib_frame_type_video:
                    if HAS_NUMPY:
                        try:
                            if frame.FourCC == ndi.NDIlib_FourCC_type_BGRA:
                                img = Image.frombytes("RGBA", (frame.XResolution, frame.YResolution), bytes(frame.pV410_data))
                                self.frame_queue.put(img, block=False)
                        except Exception:
                            pass
                ndi.NDIlib().recv_free_video(self.recv, frame)
            except Exception:
                if not self.running:
                    break
                time.sleep(0.05)


# ============================================================
# UI Компоненты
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
            short_name = self.info.source_name if hasattr(self.info, 'source_name') else self.source_name
            group = self.info.group if hasattr(self.info, 'group') else ""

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
            self.pack_configure(bg=Theme.ACCENT)
            self.name_label.configure(fg=Theme.TEXT_PRIMARY, font=("Segoe UI", 10, "bold"))
        else:
            self.pack_configure(bg=Theme.BG_MID)
            self.name_label.configure(fg=Theme.TEXT_PRIMARY, font=("Segoe UI", 10))


class SourceListFrame(ttk.Frame):
    """Список NDI источников."""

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
            header, text="🔄 Обновить", width=12,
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
                if isinstance(info, dict):
                    self.items[name].name_label.configure(text=info.get("short_name", name))
                else:
                    self.items[name].name_label.configure(text=info.source_name if hasattr(info, 'source_name') else name)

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


class VideoPreviewFrame(ttk.Frame):
    """Окно предпросмотра видео."""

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
        placeholder = self._create_placeholder(640, 360)
        self.photo = pil_to_photo(placeholder)
        if self.photo:
            self.video_canvas.create_image(320, 180, image=self.photo, anchor="center")
        else:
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
        if not HAS_PIL:
            return None
        img = Image.new("RGBA", (width, height), (10, 10, 26))
        draw = ImageDraw.Draw(img)
        cx, cy = width // 2, height // 2

        draw.ellipse(
            [cx - 40, cy - 40, cx + 40, cy + 40],
            fill=(14, 14, 30),
            outline=Theme.SUCCESS,
            width=3,
        )
        draw.ellipse(
            [cx - 20, cy - 20, cx + 20, cy + 20],
            fill=(14, 14, 30),
            outline=Theme.SUCCESS,
            width=2,
        )
        draw.polygon(
            [cx + 10, cy - 15, cx + 30, cy - 15, cx + 30, cy + 15, cx + 10, cy + 15],
            fill=Theme.SUCCESS,
        )
        draw.text(
            (cx - 70, cy + 55),
            "Нет сигнала NDI",
            fill=Theme.TEXT_SECONDARY,
        )
        return img

    def update_frame(self, img):
        if not HAS_PIL or img is None:
            return
        try:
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
        self.manager = manager

        def update():
            if self.current_source:
                frame = self.manager.get_frame(self.current_source)
                if frame:
                    self.update_frame(frame)
            self.after(33, update)

        update()


class ControlBarFrame(ttk.Frame):
    """Панель управления."""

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
            fg= Theme.ACCENT, borderwidth=0, cursor="hand2",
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


class StatusFrame(ttk.Frame):
    """Строка статуса."""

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
        self.clock_label.configure(text=datetime.now().strftime("%H:%M:%S"))
        self.after(1000, self.update_clock)


# ============================================================
# Главное приложение
# ============================================================

class NDIRemoteApp:
    """Главное приложение."""

    def __init__(self, root):
        self.root = root
        self.root.title("NDI Virtual Remote Control")
        self.root.geometry("1100x700")
        self.root.minsize(800, 500)
        self.root.configure(bg=Theme.BG_DARK)

        # Выбираем менеджер
        if HAS_PYNDI:
            self.manager = RealNDIManager()
            mode = "LIVE"
        else:
            self.manager = DemoNDIManager()
            mode = "DEMO"

        self._setup_ui()

        if mode == "LIVE":
            self.root.after(1000, self._start_real)
        else:
            self.root.after(500, self._start_demo)

        self.root.after(1000, self._ui_update_loop)
        self.root.after(0, StatusFrame(self.root).update_clock)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_ui(self):
        title_frame = tk.Frame(self.root, bg=Theme.BG_DARK, padx=15, pady=12)
        title_frame.pack(fill="x")

        mode_label = "🟢 LIVE" if isinstance(self.manager, RealNDIManager) else "🟡 DEMO"
        tk.Label(
            title_frame,
            text=f"🎛️ NDI Virtual Remote Control",
            bg=Theme.BG_DARK,
            fg=Theme.ACCENT,
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")

        tk.Label(
            title_frame,
            text=f"{mode_label} — Управление NDI потоками",
            bg=Theme.BG_DARK,
            fg=Theme.TEXT_SECONDARY,
            font=("Segoe UI", 9),
        ).pack(side="right")

        main = tk.Frame(self.root, bg=Theme.BG_DARK)
        main.pack(fill="both", expand=True, padx=4, pady=4)

        left = tk.Frame(main, bg=Theme.BG_MID, padx=2, pady=2)
        left.pack(side="left", fill="both", expand=True)

        self.source_list = SourceListFrame(left, on_source_select=self._on_source_selected)
        self.source_list.pack(fill="both", expand=True)

        right = tk.Frame(main, bg=Theme.BG_MID, padx=2, pady=2)
        right.pack(side="right", fill="both", expand=True)

        self.video_preview = VideoPreviewFrame(right)
        self.video_preview.pack(fill="both", expand=True, pady=(0, 4))

        self.control_bar = ControlBarFrame(right)
        self.control_bar.pack(fill="x")

        self.status = StatusFrame(self.root)
        self.status.pack(fill="x", padx=4, pady=4)

        # Горячие клавиши
        self.root.bind("<Control-r>", self._on_refresh)
        self.root.bind("<Key>", self._on_key)

    def _start_demo(self):
        self.status.set_status("DEMO режим — запущен")

    def _start_real(self):
        try:
            self.manager.initialize()
            self.status.set_status("NDI инициализирован. Поиск источников...")
        except Exception as e:
            self.status.set_status(f"Ошибка NDI: {e}")
            messagebox.showerror("Ошибка NDI", f"Не удалось инициализировать NDI:\n{e}")

    def _ui_update_loop(self):
        sources = self.manager.get_sources()
        self.source_list.update_sources(sources)
        count = len(sources)
        mode = "LIVE" if HAS_PYNDI else "DEMO"
        self.status.set_status(f"{mode} | Найдено источников: {count}")
        self.root.after(1000, self._ui_update_loop)

    def _on_source_selected(self, name):
        if name:
            self.video_preview.set_source(name)
            self.manager.subscribe(name)
            self.video_preview.set_info(f"Источник: {name}")
            self.video_preview.start_update_loop(self.manager)
        else:
            self.video_preview.set_info("Выберите источник для предпросмотра")

    def _on_key(self, event):
        if event.keysym == "r" and event.state & 0x4:
            self._on_refresh(event)

    def _on_refresh(self, event=None):
        self.status.set_status("Обновление...")
        self.root.after(2000, lambda: self.status.set_status("Обновлено"))

    def _on_close(self):
        self.manager.running = False
        if isinstance(self.manager, RealNDIManager):
            self.manager.shutdown()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = NDIRemoteApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
