"""
Главное приложение — Broadcast Panel (Program + Preview).
Стандартный формат видеосвитчера (ATEM, vMix, OBS).
"""

import tkinter as tk
from config import Theme, get_mode, check_dependencies
from ndi_manager import DemoNDIManager, RealNDIManager
from ui.broadcast_panel import (
    BroadcastMonitor,
    BroadcastButtons,
    BroadcastSourceList,
    BroadcastToolbar,
    BroadcastStatusBar,
    BroadcastColors,
)


class NDIRemoteApp:
    """Broadcast Panel приложение для управления NDI источниками."""

    def __init__(self, root):
        self.root = root
        self.root.title("NDI Broadcast Panel")
        self.root.geometry("1200x750")
        self.root.minsize(900, 600)
        self.root.configure(bg=BroadcastColors.BG_DARK)

        # Проверяем зависимости
        deps = check_dependencies()
        print(f"=== NDI Broadcast Panel ===")
        print(f"PIL: {deps['pil']}, NDI: {deps['ndi']}")
        
        # Определяем режим
        mode = get_mode(deps)
        self.status = mode
        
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
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Состояние сцен
        self.program_source = None  # Что в эфире (Program)
        self.preview_source = None  # Что готово к переключению (Preview)
        self._frame_loop_id = None

    def _setup_ui(self):
        """Broadcast Panel дизайн."""
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        
        # Верхняя панель
        self.toolbar = BroadcastToolbar(self.root, mode=mode)
        self.toolbar.pack(fill="x")
        
        # Основная область — два монитора
        main = tk.Frame(self.root, bg=BroadcastColors.BG_DARK)
        main.pack(fill="both", expand=True, padx=4, pady=4)
        
        # Левый монитор — PROGRAM (в эфире)
        self.program_monitor = BroadcastMonitor(
            main,
            title="PROGRAM",
            mode="program",
            size=(640, 360),
        )
        self.program_monitor.pack(side="left", fill="both", expand=True, padx=(0, 2))
        
        # Правый монитор — PREVIEW (готово к переключению)
        self.preview_monitor = BroadcastMonitor(
            main,
            title="PREVIEW",
            mode="preview",
            size=(640, 360),
        )
        self.preview_monitor.pack(side="right", fill="both", expand=True, padx=(2, 0))
        
        # Кнопки CUT / FADE
        self.buttons = BroadcastButtons(
            self.root,
            on_cut=self._on_cut,
            on_fade=self._on_fade,
        )
        self.buttons.pack(fill="x", padx=4, pady=4)
        
        # Список источников
        self.source_list = BroadcastSourceList(
            self.root,
            on_select=self._on_source_selected,
        )
        self.source_list.pack(fill="both", expand=True, padx=4, pady=(4, 0))
        
        # Строка статуса
        self.status_bar = BroadcastStatusBar(self.root)
        self.status_bar.pack(fill="x")

    def _on_source_selected(self, name, as_preview=False):
        """При выборе источника — добавляем в Preview."""
        if name == self.preview_source:
            return  # Уже в Preview
        
        # Останавливаем старый Preview loop
        self._stop_preview_loop()
        
        # Если был предыдущий Preview, отписываемся
        if self.preview_source and isinstance(self.manager, RealNDIManager):
            self.manager.unsubscribe(self.preview_source)
        
        self.preview_source = name
        
        # Подписываемся на Preview
        if isinstance(self.manager, RealNDIManager):
            self.manager.subscribe(name)
        
        self.preview_monitor.set_placeholder(f"Preview: {name.split('.')[-1]}")
        self.source_list.set_program_highlight(self.program_source)
        
        # Запускаем Preview loop
        self._start_preview_loop(name)
        
        self.status_bar.set_status(f"Preview → {name.split('.')[-1]} (нажмите CUT для переключения)")

    def _on_cut(self):
        """Мгновенное переключение Preview → Program."""
        if not self.preview_source:
            return
        
        old_program = self.program_source
        
        # Program теперь = то что было в Preview
        self.program_source = self.preview_source
        self.program_monitor.set_source_name(self.program_source)
        
        # Обновляем индикатор Program
        self.program_monitor.status_indicator.configure(
            bg=BroadcastColors.PROGRAM
        )
        
        # Если был предыдущий Program, можно отправить в Preview
        if old_program:
            self.preview_source = old_program
            self.preview_monitor.set_source_name(self.preview_source)
            self.preview_monitor.status_indicator.configure(
                bg=BroadcastColors.PREVIEW
            )
        else:
            self.preview_source = None
            self.preview_monitor.set_placeholder("Preview пуст")
        
        # Обновляем список источников
        sources = self.manager.get_sources()
        self.source_list.update_sources(sources, program_source=self.program_source)
        
        self.status_bar.set_status(f"CUT: {old_program.split('.')[-1] if old_program else 'null'} → {self.program_source.split('.')[-1]}")

    def _on_fade(self):
        """Плавное переключение (заглушка)."""
        self._on_cut()  # Пока как CUT, можно добавить анимацию
        
    def _stop_preview_loop(self):
        """Останавливает Preview frame loop."""
        if self._frame_loop_id:
            self.root.after_cancel(self._frame_loop_id)
            self._frame_loop_id = None

    def _start_preview_loop(self, source_name):
        """Запускает цикл обновления Preview."""
        def update():
            frame = self.manager.get_frame(source_name)
            if frame:
                self.preview_monitor.set_frame(frame)
                self.preview_monitor.status_indicator.configure(
                    bg=BroadcastColors.PREVIEW
                )
            
            self._frame_loop_id = self.root.after(33, update)
        
        update()

    def _stop_frame_loop(self):
        """Останавливает Program frame loop."""
        # Унаследовано от Preview logic
        pass

    def _start_demo(self):
        self.status_bar.set_status("DEMO режим — запущен")

    def _start_real(self):
        try:
            self.manager.initialize()
            import time
            time.sleep(5)
            sources = self.manager.get_sources()
            print(f"LIVE: найдено источников={len(sources)}")
            
            if sources:
                test_name = list(self.manager.sources.keys())[0]
                print(f"LIVE: тест на {test_name}...")
                recv = self.manager.subscribe(test_name)
                time.sleep(3)
                frame = self.manager.get_frame(test_name)
                
                if frame:
                    print("LIVE: OK")
                    self.status_bar.set_status("LIVE режим — готов")
                else:
                    self.manager = DemoNDIManager()
                    self.status_bar.set_status("NDI не работает → DEMO")
            else:
                self.status_bar.set_status("NDI инициализирован, источников нет")
                
        except Exception as e:
            print(f"LIVE ERROR: {e}")
            self.manager = DemoNDIManager()
            self.status_bar.set_status(f"Ошибка NDI → DEMO")

    def _ui_update_loop(self):
        sources = self.manager.get_sources()
        self.source_list.update_sources(sources, program_source=self.program_source)
        count = len(sources)
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        pgm = self.program_source.split(".")[-1] if self.program_source else "—"
        pvs = self.preview_source.split(".")[-1] if self.preview_source else "—"
        self.status_bar.set_status(f"{mode} | Sources: {count} | PGM: {pgm} | PVS: {pvs}")
        self.root.after(1000, self._ui_update_loop)

    def _on_close(self):
        self._stop_preview_loop()
        self.manager.running = False
        if isinstance(self.manager, RealNDIManager):
            self.manager.shutdown()
        self.root.destroy()
