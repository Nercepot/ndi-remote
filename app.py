"""
Главное приложение — vMix стиль (Program + Preview).
Первый источник идёт в Preview, кнопки PGM/PVS для выбора.
"""

import tkinter as tk
from config import Theme, get_mode, check_dependencies
from ndi_manager import DemoNDIManager, RealNDIManager, ACCELERATOR
from ui.v_mix_panel import (
    VMixMonitor,
    VMixButtons,
    VMixSourceGrid,
    VMixToolbar,
    VMixStatusBar,
    VMixColors,
)


class NDIRemoteApp:
    """vMix Panel — Program + Preview с выбором сцены."""

    def __init__(self, root):
        self.root = root
        self.root.title("NDI Broadcast Panel (vMix)")
        self.root.geometry("1200x750")
        self.root.minsize(900, 600)
        self.root.configure(bg=VMixColors.BG_DARK)

        deps = check_dependencies()
        print(f"=== NDI vMix Panel ===")
        print(f"PIL: {deps['pil']}, NDI: {deps['ndi']}")
        
        mode = get_mode(deps)
        self.status = mode
        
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

        self.program_source = None
        self.preview_source = None
        self._program_frame_id = None
        self._preview_frame_id = None

    def _setup_ui(self):
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        
        self.toolbar = VMixToolbar(self.root, mode=mode)
        self.toolbar.pack(fill="x")
        
        main = tk.Frame(self.root, bg=VMixColors.BG_DARK)
        main.pack(fill="both", expand=True, padx=4, pady=4)
        
        # PROGRAM (в эфире)
        self.program_monitor = VMixMonitor(
            main, title="PROGRAM", mode="program", accelerator=ACCELERATOR
        )
        self.program_monitor.pack(side="left", fill="both", expand=True, padx=(0, 2))
        
        # PREVIEW (готово к переключению)
        self.preview_monitor = VMixMonitor(
            main, title="PREVIEW", mode="preview", accelerator=ACCELERATOR
        )
        self.preview_monitor.pack(side="right", fill="both", expand=True, padx=(2, 0))
        
        self.buttons = VMixButtons(
            self.root,
            on_cut=self._on_cut,
            on_fade=self._on_fade,
        )
        self.buttons.pack(fill="x", padx=4, pady=4)
        
        self.source_grid = VMixSourceGrid(self.root, on_select=self._on_source_selected)
        self.source_grid.pack(fill="x", padx=4, pady=(4, 0))
        
        self.status_bar = VMixStatusBar(self.root)
        self.status_bar.pack(fill="x")

    def _on_source_selected(self, name, as_program=False, as_preview=False):
        """Выбор источника с указанием сцены."""
        # Останавливаем старые loop'ы
        self._stop_program_loop()
        self._stop_preview_loop()
        
        # Отписываемся от старых источников
        if self.preview_source and isinstance(self.manager, RealNDIManager):
            self.manager.unsubscribe(self.preview_source)
        if self.program_source and self.program_source != self.preview_source:
            self.manager.unsubscribe(self.program_source)
        
        if as_program:
            # Добавляем в Program
            self.program_source = name
            if isinstance(self.manager, RealNDIManager):
                self.manager.subscribe(name)
            self.program_monitor.set_source_name(self.program_source)
            self.program_monitor.status_indicator.configure(bg=VMixColors.PROGRAM)
            self._start_program_loop(name)
            
            # Preview = старый Program если был
            if not self.preview_source:
                self.preview_source = name
                self.preview_monitor.set_source_name(self.preview_source)
                self.preview_monitor.status_indicator.configure(bg=VMixColors.PREVIEW)
                self._start_preview_loop(name)
            
            self.status_bar.set_status(f"PGM → {name.split('.')[-1]}")
        
        elif as_preview:
            # Добавляем в Preview
            self.preview_source = name
            if isinstance(self.manager, RealNDIManager):
                self.manager.subscribe(name)
            self.preview_monitor.set_source_name(self.preview_source)
            self.preview_monitor.status_indicator.configure(bg=VMixColors.PREVIEW)
            self._start_preview_loop(name)
            
            # Если Program пустой — тоже показываем
            if not self.program_source:
                self.program_source = name
                if isinstance(self.manager, RealNDIManager):
                    self.manager.subscribe(name)
                self.program_monitor.set_source_name(self.program_source)
                self.program_monitor.status_indicator.configure(bg=VMixColors.PROGRAM)
                self._start_program_loop(name)
            
            self.status_bar.set_status(f"PVS → {name.split('.')[-1]} (нажмите CUT)")
        
        else:
            # Клик без кнопки — добавляем в Preview
            self.preview_source = name
            if isinstance(self.manager, RealNDIManager):
                self.manager.subscribe(name)
            self.preview_monitor.set_source_name(self.preview_source)
            self.preview_monitor.status_indicator.configure(bg=VMixColors.PREVIEW)
            self._start_preview_loop(name)
            
            if not self.program_source:
                self.program_source = name
                if isinstance(self.manager, RealNDIManager):
                    self.manager.subscribe(name)
                self.program_monitor.set_source_name(self.program_source)
                self.program_monitor.status_indicator.configure(bg=VMixColors.PROGRAM)
                self._start_program_loop(name)
            
            self.status_bar.set_status(f"PVS → {name.split('.')[-1]} (нажмите CUT)")
        
        self.source_grid.set_program_highlight(self.program_source)
        sources = self.manager.get_sources()
        self.source_grid.update_sources(
            sources,
            program_source=self.program_source,
            preview_source=self.preview_source,
        )

    def _on_cut(self):
        """Мгновенное переключение Preview → Program."""
        if not self.preview_source:
            return
        
        old_program = self.program_source
        
        # Останавливаем оба loop'а ПЕРЕД переключением
        self._stop_program_loop()
        self._stop_preview_loop()
        
        # Program = Preview
        self.program_source = self.preview_source
        self.program_monitor.set_source_name(self.program_source)
        self.program_monitor.status_indicator.configure(bg=VMixColors.PROGRAM)
        
        # Подписываемся на новый Program
        if isinstance(self.manager, RealNDIManager):
            self.manager.subscribe(self.program_source)
        
        # Запускаем Program loop
        self._start_program_loop(self.program_source)
        
        # Старый Program → Preview
        if old_program:
            self.preview_source = old_program
            self.preview_monitor.set_source_name(self.preview_source)
            self.preview_monitor.status_indicator.configure(bg=VMixColors.PREVIEW)
            
            # Подписываемся на новый Preview
            if isinstance(self.manager, RealNDIManager):
                self.manager.subscribe(old_program)
            
            # Запускаем Preview loop
            self._start_preview_loop(old_program)
        
        sources = self.manager.get_sources()
        self.source_grid.update_sources(
            sources,
            program_source=self.program_source,
            preview_source=self.preview_source,
        )
        
        self.status_bar.set_status(
            f"CUT: {old_program.split('.')[-1] if old_program else 'null'} → {self.program_source.split('.')[-1]}"
        )

    def _on_fade(self):
        self._on_cut()

    def _stop_program_loop(self):
        if self._program_frame_id:
            self.root.after_cancel(self._program_frame_id)
            self._program_frame_id = None

    def _stop_preview_loop(self):
        if self._preview_frame_id:
            self.root.after_cancel(self._preview_frame_id)
            self._preview_frame_id = None

    def _start_program_loop(self, source_name):
        def update():
            frame = self.manager.get_frame(source_name)
            if frame:
                self.program_monitor.set_frame(frame)
            self._program_frame_id = self.root.after(33, update)
        update()

    def _start_preview_loop(self, source_name):
        def update():
            frame = self.manager.get_frame(source_name)
            if frame:
                self.preview_monitor.set_frame(frame)
            self._preview_frame_id = self.root.after(33, update)
        update()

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
                # Первый источник идёт в Preview
                test_name = list(sources.keys())[0]
                print(f"LIVE: тест на {test_name}...")
                recv = self.manager.subscribe(test_name)
                time.sleep(3)
                frame = self.manager.get_frame(test_name)
                
                if frame:
                    print("LIVE: OK")
                    # Первый источник в Preview
                    self.preview_source = test_name
                    self.preview_monitor.set_source_name(self.preview_source)
                    self.preview_monitor.status_indicator.configure(bg=VMixColors.PREVIEW)
                    self._start_preview_loop(test_name)
                    
                    # Если Program пустой — тоже показываем
                    self.program_source = test_name
                    self.program_monitor.set_source_name(self.program_source)
                    self.program_monitor.status_indicator.configure(bg=VMixColors.PROGRAM)
                    self._start_program_loop(test_name)
                    
                    self.status_bar.set_status("LIVE → Preview готов (нажмите CUT)")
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
        self.source_grid.update_sources(
            sources,
            program_source=self.program_source,
            preview_source=self.preview_source,
        )
        
        # Обновляем мини-превью для обоих активных источников
        if self.program_source:
            frame = self.manager.get_frame(self.program_source)
            if frame:
                self.source_grid.update_preview(self.program_source, frame)
        
        if self.preview_source and self.preview_source != self.program_source:
            frame = self.manager.get_frame(self.preview_source)
            if frame:
                self.source_grid.update_preview(self.preview_source, frame)
        
        count = len(sources)
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        pgm = self.program_source.split(".")[-1] if self.program_source else "—"
        pvs = self.preview_source.split(".")[-1] if self.preview_source else "—"
        self.status_bar.set_status(f"{mode} | Sources: {count} | PGM: {pgm} | PVS: {pvs}")
        self.root.after(1000, self._ui_update_loop)

    def _on_close(self):
        self._stop_program_loop()
        self._stop_preview_loop()
        self.manager.running = False
        if isinstance(self.manager, RealNDIManager):
            self.manager.shutdown()
        self.root.destroy()
