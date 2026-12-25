"""
Главное приложение — OBS Studio дизайн.
"""

import tkinter as tk
from config import Theme, get_mode, check_dependencies
from ndi_manager import DemoNDIManager, RealNDIManager, NDIFinderThread
from ui.obs_design import OBSMonitor, OBSSourceList, OBSStatusBar, OBSToolbar, OBSColors


class NDIRemoteApp:
    """Главное приложение NDI Remote Control Panel."""

    def __init__(self, root):
        self.root = root
        self.root.title("NDI Virtual Remote")
        self.root.geometry("1200x700")
        self.root.minsize(900, 600)
        self.root.configure(bg=OBSColors.BG_DARK)

        deps = check_dependencies()
        print(f"=== NDI Virtual Remote ===")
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

        # Текущий выбранный источник и ID after-цикла
        self.current_source = None
        self._frame_loop_id = None

    def _setup_ui(self):
        """OBS Studio дизайн."""
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        self.toolbar = OBSToolbar(self.root, mode=mode)
        self.toolbar.pack(fill="x")
        
        main = tk.Frame(self.root, bg=OBSColors.BG_DARK)
        main.pack(fill="both", expand=True, padx=4, pady=4)
        
        # Верхняя панель — Preview монитор
        top = tk.Frame(main, bg=OBSColors.PANEL_BG, bd=1, relief="raised")
        top.pack(fill="both", expand=True, padx=2, pady=(0, 2))
        
        self.video_monitor = OBSMonitor(top, title="Preview", size=(640, 360))
        self.video_monitor.pack(fill="both", expand=True)
        
        # Нижняя панель — источники NDI
        bottom = tk.Frame(main, bg=OBSColors.PANEL_BG, bd=1, relief="raised")
        bottom.pack(fill="x", padx=2, pady=(0, 2))
        
        self.source_list = OBSSourceList(bottom, on_select=self._on_source_selected)
        self.source_list.pack(fill="both", expand=True)
        
        self.status_bar = OBSStatusBar(self.root)
        self.status_bar.pack(fill="x")

    def _stop_frame_loop(self):
        """Останавливает текущий frame loop."""
        if self._frame_loop_id:
            self.root.after_cancel(self._frame_loop_id)
            self._frame_loop_id = None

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
                print(f"LIVE: подписка на {test_name}...")
                recv = self.manager.subscribe(test_name)
                time.sleep(3)
                frame = self.manager.get_frame(test_name)
                
                if frame:
                    print("LIVE: OK — захват кадров работает")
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

    def _ui_update_loop(self):
        sources = self.manager.get_sources()
        self.source_list.update_sources(sources)
        count = len(sources)
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        self.status_bar.set_status(f"{mode} | Найдено источников: {count}")
        self.root.after(1000, self._ui_update_loop)

    def _on_source_selected(self, name):
        """При выборе источника — подписываемся и запускаем frame loop."""
        if name == self.current_source:
            return  # Уже выбран
        
        # Останавливаем старый frame loop
        self._stop_frame_loop()
        
        # Отписываемся от старого источника
        if self.current_source and isinstance(self.manager, RealNDIManager):
            self.manager.unsubscribe(self.current_source)
        
        self.current_source = name
        
        # Подписываемся на новый источник
        if isinstance(self.manager, RealNDIManager):
            self.manager.subscribe(name)
        
        self.video_monitor.set_placeholder(f"Источник: {name.split('.')[-1]}")
        self.video_monitor.update_status("preview")
        
        # Запускаем новый frame loop
        self._start_frame_loop(name)

    def _start_frame_loop(self, source_name):
        """Запускает цикл обновления кадров с правильным stop."""
        def update():
            frame = self.manager.get_frame(source_name)
            if frame:
                self.video_monitor.set_frame(frame)
                self.video_monitor.update_status("program")
            
            # Планируем следующий кадр через 33ms (~30fps)
            self._frame_loop_id = self.root.after(33, update)
        
        update()

    def _on_close(self):
        self._stop_frame_loop()
        self.manager.running = False
        if isinstance(self.manager, RealNDIManager):
            self.manager.shutdown()
        self.root.destroy()
