"""
Главное приложение — объединяет все компоненты.
"""

import tkinter as tk
from tkinter import messagebox
from datetime import datetime
from config import Theme, get_mode, check_dependencies
from ndi_manager import DemoNDIManager, RealNDIManager
from ui.panels import VideoPreviewFrame, ControlBarFrame, StatusFrame, SourceListFrame


class NDIRemoteApp:
    """Главное приложение NDI Remote Control Panel."""

    def __init__(self, root):
        self.root = root
        self.root.title("NDI Virtual Remote Control")
        self.root.geometry("1100x700")
        self.root.minsize(800, 500)
        self.root.configure(bg=Theme.BG_DARK)

        # Проверяем зависимости
        deps = check_dependencies()
        print(f"=== {'='*50}\n  NDI Virtual Remote Control — checking dependencies\n  PIL: {deps['pil']}\n  NDI: {deps['ndi']}\n  tkinter: {deps['tkinter']}\n=== {'='*50}")
        
        # Определяем режим
        mode = get_mode(deps)
        self.status = mode  # Для UI

        # Создаём менеджер
        if mode == "LIVE":
            self.manager = RealNDIManager()
        else:
            self.manager = DemoNDIManager()

        self._setup_ui()

        if mode == "LIVE":
            self.root.after(1000, self._start_real)
        else:
            self.root.after(500, self._start_demo)

        self.root.after(1000, self._ui_update_loop)
        self.root.after(0, StatusFrame(self.root).update_clock)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_ui(self):
        """Создаёт пользовательский интерфейс."""
        # Заголовок
        mode_label = "🟢 LIVE" if isinstance(self.manager, RealNDIManager) else "🟡 DEMO"
        title_frame = tk.Frame(self.root, bg=Theme.BG_DARK, padx=15, pady=12)
        title_frame.pack(fill="x")

        tk.Label(
            title_frame,
            text="🎛️ NDI Virtual Remote Control",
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

        # Основная область
        main = tk.Frame(self.root, bg=Theme.BG_DARK)
        main.pack(fill="both", expand=True, padx=4, pady=4)

        # Левая панель
        left = tk.Frame(main, bg=Theme.BG_MID, padx=2, pady=2)
        left.pack(side="left", fill="both", expand=True)

        self.source_list = SourceListFrame(left, on_source_select=self._on_source_selected)
        self.source_list.pack(fill="both", expand=True)

        # Правая панель
        right = tk.Frame(main, bg=Theme.BG_MID, padx=2, pady=2)
        right.pack(side="right", fill="both", expand=True)

        self.video_preview = VideoPreviewFrame(right)
        self.video_preview.pack(fill="both", expand=True, pady=(0, 4))

        self.control_bar = ControlBarFrame(right)
        self.control_bar.pack(fill="x")

        # Статус
        self.status_bar = StatusFrame(self.root)
        self.status_bar.pack(fill="x", padx=4, pady=4)

        # Горячие клавиши
        self.root.bind("<Control-r>", self._on_refresh)
        self.root.bind("<Key>", self._on_key)

    def _start_demo(self):
        """Запускает демо-режим."""
        self.status_bar.set_status("DEMO режим — запущен")

    def _start_real(self):
        """Запускает LIVE режим с NDI."""
        try:
            self.manager.initialize()
            # initialize() уже вызывает _start_finder() — НЕ вызываем повторно
            
            # Ждём пока finder найдёт источники и receiver начнёт захват
            import time
            time.sleep(5)
            sources = self.manager.get_sources()
            print(f"LIVE: найдено источников={len(sources)}")
            
            if sources:
                # Пробуем подписаться и захватить кадр
                test_name = list(self.manager.sources.keys())[0]
                print(f"LIVE: подписка на {test_name}...")
                
                recv = self.manager.subscribe(test_name)
                print(f"LIVE: subscribe вернул={recv}")
                
                time.sleep(3)
                
                # Проверка очереди
                q = self.manager._frame_queues.get(test_name)
                print(f"LIVE: очередь={q}, threads={len(self.manager._recv_threads)}")
                
                frame = self.manager.get_frame(test_name)
                print(f"LIVE: кадр={frame is not None}")
                
                if frame:
                    print("LIVE: ✓ Захват кадров работает")
                    self.status_bar.set_status("LIVE режим — NDI работает")
                else:
                    print("LIVE: Захват кадров не работает → DEMO")
                    self.manager = DemoNDIManager()
                    self.status_bar.set_status("NDI найден, но захват кадров не работает (DEMO)")
            else:
                self.status_bar.set_status("NDI инициализирован, источники не найдены")
                
        except Exception as e:
            print(f"LIVE ERROR: {e}")
            import traceback
            traceback.print_exc()
            self.status_bar.set_status(f"Ошибка NDI: {e}. DEMO режим")
            self.manager = DemoNDIManager()
            self.status_bar.set_status("DEMO режим — запущен")

    def _start_finder(self):
        """Запускает поток поиска источников."""
        try:
            import NDIlib as ndi
            self.manager.ndi_instance = ndi.find_create_v2()
            self.manager.finders["main"] = self.manager.ndi_instance
            self.manager._finder_thread = NDIFinderThread(self.manager.ndi_instance, self.manager)
            self.manager._finder_thread.start()
            print("Finder started")
        except Exception as e:
            print(f"Ошибка запуска finder: {e}")

    def _ui_update_loop(self):
        """Периодически обновляет UI."""
        sources = self.manager.get_sources()
        self.source_list.update_sources(sources)
        count = len(sources)
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        self.status_bar.set_status(f"{mode} | Найдено источников: {count}")
        self.root.after(1000, self._ui_update_loop)

    def _on_source_selected(self, name):
        """Выбор источника."""
        if name:
            self.video_preview.set_source(name)
            self.manager.subscribe(name)
            self.video_preview.set_info(f"Источник: {name}")
            self.video_preview.start_update_loop(self.manager)
        else:
            self.video_preview.set_info("Выберите источник для предпросмотра")

    def _on_key(self, event):
        """Обработка горячих клавиш."""
        if event.keysym == "r" and event.state & 0x4:
            self._on_refresh(event)

    def _on_refresh(self, event=None):
        """Обновляет список источников."""
        self.status_bar.set_status("Обновление...")
        self.root.after(2000, lambda: self.status_bar.set_status("Обновлено"))

    def _on_close(self):
        """Закрывает приложение."""
        self.manager.running = False
        if isinstance(self.manager, RealNDIManager):
            self.manager.shutdown()
        self.root.destroy()


# Импорт NDIFinderThread для использования в _start_finder
from ndi_manager import NDIFinderThread
