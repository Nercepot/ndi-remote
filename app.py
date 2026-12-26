"""
Главное приложение — vMix стиль (Program + Preview).
Первый источник идёт в Preview, кнопки PGM/PVS для выбора.
"""

import tkinter as tk
import socket
import threading
import json
import os
import sys
from config import Theme, get_mode, check_dependencies
from ndi_manager import DemoNDIManager, RealNDIManager, ACCELERATOR
from metrics import (
    get_metrics,
    update_metrics,
    record_frame_metrics,
    record_error_metrics,
    set_gpu_metrics,
    start_metrics_server,
)
from fifine_controller import get_fifine_controller
from ui.source_settings import load_source_config, save_source_config, SourceSettingsDialog
from ui.v_mix_panel import (
    VMixMonitor,
    VMixButtons,
    VMixSourceGrid,
    VMixSourceStrip,
    VMixToolbar,
    VMixStatusBar,
    VMixColors,
)

# UTF-8 вывод
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


class NDIRemoteApp:
    """vMix Panel — Program + Preview с выбором сцены."""

    def __init__(self, root):
        self.root = root
        self.root.title("NDI Broadcast Panel (vMix)")
        self.root.geometry("1200x750")
        self.root.minsize(900, 600)
        self.root.configure(bg=VMixColors.BG_PRIMARY)

        deps = check_dependencies()
        print(f"=== NDI vMix Panel ===")
        print(f"PIL: {deps['pil']}, NDI: {deps['ndi']}")
        
        mode = get_mode(deps)
        self.status = mode
        sys.stderr.write(f"APP [__init__]: mode={mode}, deps={deps}\n")
        sys.stderr.flush()
        
        if mode == "LIVE":
            self.manager = RealNDIManager()
            sys.stderr.write(f"APP: RealNDIManager created\n")
            sys.stderr.flush()
            # Сразу запускаем инициализацию, не ждём root.after
            sys.stderr.write("APP: Calling manager.initialize() immediately...\n")
            sys.stderr.flush()
            try:
                self.manager.initialize()
                sys.stderr.write(f"APP: NDI initialized OK\n")
                sys.stderr.flush()
                # Сразу пробуем найти источники
                import time
                for i in range(20):
                    sources = self.manager.get_sources()
                    if sources:
                        sys.stderr.write(f"APP: Found {len(sources)} sources after {i*0.5}s\n")
                        sys.stderr.flush()
                        break
                    if i % 8 == 0:
                        sys.stderr.write(f"APP: Searching... ({i*0.5}s)\n")
                        sys.stderr.flush()
                    time.sleep(0.5)
            except Exception as e:
                sys.stderr.write(f"APP: NDI initialize FAILED: {e}\n")
                sys.stderr.flush()
                import traceback
                traceback.print_exc()
        else:
            self.manager = DemoNDIManager()
            sys.stderr.write(f"APP: DemoNDIManager (mode={mode})\n")
            sys.stderr.flush()

        self._setup_ui()
        
        # FIFINE D6 контроллер
        self.fifine = get_fifine_controller()
        if self.fifine:
            self._register_fifine_callbacks()
        
        # TCP server для Stream Deck плагина
        self._start_tcp_server()
        
        # Запускаем сервер метрик
        self.metrics_server = start_metrics_server()

        # HTTP-интеграция с плагином FIFINE D6 (SDK v2)
        import metrics as metrics_mod
        metrics_mod.set_action_handler(self._plugin_action)
        metrics_mod.set_state_provider(self._plugin_state)
        
        # Устанавливаем GPU метрики
        set_gpu_metrics(ACCELERATOR)
        
        # Загружаем конфигурацию Fifine D6
        self.d6_config = self._load_d6_config()
        
        # Конфигурация рядов источников (PGM/PVS) + флаг авто-назначения
        self.source_config = load_source_config()
        self._auto_assigned = bool(
            self.source_config.get("pgm_row") or self.source_config.get("pvs_row")
        )
        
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

    def _register_fifine_callbacks(self):
        """Регистрирует callback'и для кнопок FIFINE D6."""
        # BTN1 (note 60) → CUT
        self.fifine.register_callback(60, self._on_cut)
        
        # BTN2 (note 61) → FADE
        self.fifine.register_callback(61, self._on_fade)
        
        # BTN3 (note 62) → PGM (добавить первый источник в Program)
        def on_fifine_pgm():
            sources = self.manager.get_sources()
            if sources:
                names = list(sources.keys()) if isinstance(sources, dict) else [s.source_name for s in sources]
                first = names[0]
                self._on_source_selected(first, as_program=True)
                self.status_bar.set_status(f"FIFINE PGM: {first.split('.')[-1]}")
        self.fifine.register_callback(62, on_fifine_pgm)
        
        # BTN4 (note 63) → PVS (добавить источник в Preview)
        def on_fifine_pvs():
            sources = self.manager.get_sources()
            names = list(sources.keys()) if isinstance(sources, dict) else [s.source_name for s in sources]
            for name in names:
                if name != self.program_source:
                    self._on_source_selected(name, as_preview=True)
                    self.status_bar.set_status(f"FIFINE PVS: {name.split('.')[-1]}")
                    return
        self.fifine.register_callback(63, on_fifine_pvs)
        
        # ENC_LEFT (note 64) → Пред. источник
        def on_fifine_prev():
            self._cycle_source(-1)
        self.fifine.register_callback(64, on_fifine_prev)
        
        # ENC_RIGHT (note 65) → След. источник
        def on_fifine_next():
            self._cycle_source(1)
        self.fifine.register_callback(65, on_fifine_next)
        
        # POT1 (CC 1) → Volume (пока заглушка)
        def on_fifine_volume(value):
            self.status_bar.set_status(f"FIFINE Volume: {value}")
        self.fifine.register_callback(1, on_fifine_volume)
        
        # Обновляем статус FIFINE
        info = self.fifine.get_device_info()
        self.status_bar.set_fifine_status(info)
        
        print(f"FIFINE D6: Registered {len(self.fifine.button_map)} button(s)")

    def _load_d6_config(self):
        """Загружает конфигурацию кнопок Fifine D6 из JSON."""
        config_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "config_d6.json"
        )
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            print(f"FIFINE D6: Loaded config with {len(config['buttons'])} buttons")
            return config
        except Exception as e:
            print(f"FIFINE D6: Config load error ({e}), using defaults")
            return None

    # --- HTTP-интеграция с плагином FIFINE D6 (вызывается из HTTP-потока) ---

    def _plugin_action(self, action: str, payload: dict):
        """Обработчик действий кнопок плагина. Выполняется в UI-потоке через after()."""
        self.root.after(0, lambda: self._plugin_action_ui(action, payload))
        return True

    def _plugin_action_ui(self, action: str, payload: dict):
        """Действия плагина в контексте UI-потока."""
        try:
            if action == "cut":
                self._on_cut()
            elif action == "fade":
                self._on_fade()
            elif action == "pgm":
                name = payload.get("source")
                if not name:
                    sources = self.manager.get_sources()
                    names = self._source_names()
                    name = names[0] if names else None
                if name:
                    self._on_source_selected(name, as_program=True)
                    self.status_bar.set_status(f"Plugin PGM: {name.split('.')[-1]}")
            elif action == "pvs":
                name = payload.get("source")
                if not name:
                    names = self._source_names()
                    name = next((n for n in names if n != self.program_source), None)
                if name:
                    self._on_source_selected(name, as_preview=True)
                    self.status_bar.set_status(f"Plugin PVS: {name.split('.')[-1]}")
            elif action == "prev":
                self._cycle_source(-1)
            elif action == "next":
                self._cycle_source(1)
            elif action == "volume":
                value = payload.get("value", 0)
                self.status_bar.set_status(f"Plugin Volume: {value}")
            else:
                sys.stderr.write(f"APP: unknown plugin action: {action}\n")
                return False
            return True
        except Exception as e:
            sys.stderr.write(f"APP: plugin action error ({action}): {e}\n")
            return False

    def _plugin_state(self, op: str, payload=None):
        """Провайдер состояния для HTTP (вызывается из HTTP-потока)."""
        if op == "get_sources":
            names = self._source_names()
            return {
                "sources": names,
                "program": self.program_source,
                "preview": self.preview_source,
            }
        if op == "get_config":
            return self.d6_config or {}
        return {}

    def _source_names(self):
        """Имена NDI-источников (поток-безопасно не гарантируется — только из HTTP)."""
        sources = self.manager.get_sources()
        if isinstance(sources, dict):
            return list(sources.keys())
        if isinstance(sources, list):
            return [s.source_name if hasattr(s, "source_name") else str(s) for s in sources]
        return []
    
    def _get_sources_for_action(self, action: str, source_index: int = 0):
        """
        Получает источник для действия PGM/PVS.
        
        Args:
            action: 'pgm' или 'pvs'
            source_index: индекс источника в списке (0, 1, 2, 3)
        """
        sources = self.manager.get_sources()
        
        # Поддержка dict и list
        if isinstance(sources, dict):
            source_list = list(sources.keys())
        elif isinstance(sources, list):
            source_list = [s.source_name if hasattr(s, 'source_name') else str(s) for s in sources]
        else:
            source_list = []
        
        if source_index < len(source_list):
            return source_list[source_index]
        elif source_list:
            return source_list[0]
        return None

    def _start_tcp_server(self):
        """Запускает TCP сервер для Stream Deck плагина."""
        self._tcp_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._tcp_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            self._tcp_server_socket.bind(('127.0.0.1', 18672))
            self._tcp_server_socket.listen(5)
            print("NDI Remote: TCP server started on port 18672")
            
            self._tcp_thread = threading.Thread(
                target=self._tcp_listen_loop,
                daemon=True
            )
            self._tcp_thread.start()
        except Exception as e:
            print(f"NDI Remote: TCP server start error ({e})")

    def _tcp_listen_loop(self):
        """Фоновый цикл прослушивания TCP соединений."""
        try:
            while True:
                try:
                    client_socket, addr = self._tcp_server_socket.accept()
                    print(f"NDI Remote: Connection from {addr}")
                    
                    # Обрабатываем в отдельном потоке
                    thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, addr),
                        daemon=True
                    )
                    thread.start()
                except Exception as e:
                    print(f"NDI Remote: TCP accept error ({e})")
        except Exception as e:
            print(f"NDI Remote: TCP listen error ({e})")

    def _handle_client(self, client_socket, addr):
        """Обрабатывает подключение клиента (Stream Deck plugin)."""
        try:
            while True:
                data = client_socket.recv(4096)
                if not data:
                    break
                
                message = data.decode('utf-8')
                print(f"NDI Remote: Received from {addr}: {message}")
                
                try:
                    import json
                    msg = json.loads(message)
                    
                    if msg.get("type") == "streamdeck_event":
                        action = msg.get("action", "")
                        button_id = msg.get("button_id", "")
                        data = msg.get("data", {})
                        
                        # Если button_id есть в data, используем его
                        if not button_id and "button_id" in data:
                            button_id = data["button_id"]
                        
                        self._process_streamdeck_action(action, data, button_id)
                        
                        # Отвечаем OK
                        client_socket.sendall(b"OK\n")
                    
                    elif msg.get("type") == "bridge_event":
                        action = msg.get("action", "")
                        button_id = msg.get("button_id", "")
                        
                        print(f"FIFINE Bridge: {action} (button {button_id})")
                        self._process_streamdeck_action(action, {}, button_id)
                        
                        client_socket.sendall(b'{"status":"ok"}\n')
                except json.JSONDecodeError:
                    print(f"NDI Remote: Invalid JSON from {addr}")
                except Exception as e:
                    print(f"NDI Remote: Client handle error ({e})")
        except Exception as e:
            print(f"NDI Remote: Client error ({e})")
        finally:
            client_socket.close()

    def _process_streamdeck_action(self, action: str, data: dict, button_id: str = ""):
        """Обрабатывает действие от Stream Deck с учётом конфигурации."""
        # Используем button_id из аргумента или из data
        if not button_id:
            button_id = data.get("button_id", "")
        instance = data.get("instance", 0)
        
        # Получаем конфигурацию кнопки
        btn_config = None
        if self.d6_config and button_id:
            # Ищем кнопку по ID в конфигурации
            for key, btn in self.d6_config["buttons"].items():
                if str(btn.get("id", "")) == str(button_id):
                    btn_config = btn
                    break
        
        # Если конфигурация не найдена, используем action напрямую
        if not btn_config:
            btn_config = {"action": action, "label": action.upper()}
        
        actual_action = btn_config.get("action", action)
        source_index = btn_config.get("source_index", 0)
        label = btn_config.get("label", action)
        
        if actual_action == "cut":
            self.root.after(0, self._on_cut)
            self.status_bar.set_status(f"StreamDeck: {label} — CUT")
        elif actual_action == "fade":
            self.root.after(0, self._on_fade)
            self.status_bar.set_status(f"StreamDeck: {label} — FADE")
        elif actual_action == "pgm":
            source_name = self._get_sources_for_action("pgm", source_index)
            if source_name:
                self.root.after(0, lambda s=source_name: self._on_source_selected(s, as_program=True))
                self.status_bar.set_status(f"StreamDeck: {label} → PGM ({source_name.split('.')[-1]})")
        elif actual_action == "pvs":
            source_name = self._get_sources_for_action("pvs", source_index)
            if source_name:
                self.root.after(0, lambda s=source_name: self._on_source_selected(s, as_preview=True))
                self.status_bar.set_status(f"StreamDeck: {label} → PVS ({source_name.split('.')[-1]})")
        elif actual_action == "source_prev":
            self.root.after(0, lambda: self._cycle_source(-1))
            self.status_bar.set_status(f"StreamDeck: {label} — Prev")
        elif actual_action == "source_next":
            self.root.after(0, lambda: self._cycle_source(1))
            self.status_bar.set_status(f"StreamDeck: {label} — Next")
        elif actual_action.startswith("custom_"):
            self.status_bar.set_status(f"StreamDeck: {label} — Custom ({actual_action})")

    def _setup_ui(self):
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        
        self.toolbar = VMixToolbar(self.root, mode=mode,
                                   on_settings=self._open_source_settings)
        self.toolbar.pack(fill="x")
        
        # --- ATEM-раскладка: два столбца (PGM | PVS) ---
        main = tk.Frame(self.root, bg=VMixColors.BG_PRIMARY)
        main.pack(fill="both", expand=True, padx=4, pady=4)

        left_col = tk.Frame(main, bg=VMixColors.BG_PRIMARY)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 2))
        right_col = tk.Frame(main, bg=VMixColors.BG_PRIMARY)
        right_col.pack(side="right", fill="both", expand=True, padx=(2, 0))

        # PROGRAM (в эфире) + полоса источников PGM под монитором
        self.program_monitor = VMixMonitor(
            left_col, title="PROGRAM", mode="program", accelerator=ACCELERATOR
        )
        self.program_monitor.pack(fill="both", expand=True)
        self.pgm_strip = VMixSourceStrip(
            left_col, on_select=self._on_pgm_selected,
            title="PGM", accent=VMixColors.PROGRAM,
        )
        self.pgm_strip.pack(fill="x", pady=(4, 0))

        # PREVIEW (готово к переключению) + полоса источников PVS под монитором
        self.preview_monitor = VMixMonitor(
            right_col, title="PREVIEW", mode="preview", accelerator=ACCELERATOR
        )
        self.preview_monitor.pack(fill="both", expand=True)
        self.pvs_strip = VMixSourceStrip(
            right_col, on_select=self._on_pvs_selected,
            title="PVS", accent=VMixColors.PREVIEW,
        )
        self.pvs_strip.pack(fill="x", pady=(4, 0))

        # Показываем окно сразу для отладки
        self.root.deiconify()
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.after(100, lambda: self.root.attributes('-topmost', False))

        # --- Переходы (CUT / FADE), по центру, как в ATEM ---
        self.buttons = VMixButtons(
            self.root,
            on_cut=self._on_cut,
            on_fade=self._on_fade,
        )
        self.buttons.pack(fill="x", padx=4, pady=4)

        # Прочие источники (не назначенные в ряды) — клик = в Preview
        self.other_strip = VMixSourceStrip(
            self.root, on_select=self._on_other_selected,
            title="ДРУГИЕ", accent=VMixColors.TEXT_MUTED,
            thumb_w=96, thumb_h=54,
        )
        self.other_strip.pack(fill="x", padx=4, pady=(0, 4))

        self.status_bar = VMixStatusBar(self.root)
        self.status_bar.pack(fill="x")

    def _on_pgm_selected(self, name):
        """Клик по источнику в полосе PGM (под PROGRAM) → сразу в эфир."""
        self._on_source_selected(name, as_program=True)

    def _on_pvs_selected(self, name):
        """Клик по источнику в полосе PVS (под PREVIEW) → в предпросмотр."""
        self._on_source_selected(name, as_preview=True)

    def _on_other_selected(self, name):
        """Клик по источнику из «других» → в предпросмотр."""
        self._on_source_selected(name, as_preview=True)

    def _open_source_settings(self):
        """Открывает диалог настройки рядов источников (⚙ в тулбаре)."""
        sources = self._source_names()
        SourceSettingsDialog(
            self.root, sources, self.source_config,
            on_apply=self._apply_source_config,
        )

    def _apply_source_config(self, cfg):
        """Применяет сохранённую конфигурацию рядов."""
        self.source_config = cfg
        self._auto_assigned = True
        sources = self.manager.get_sources()
        # Подписываемся на источники из рядов, чтобы превью сразу ожило
        if isinstance(self.manager, RealNDIManager):
            for s in list(cfg.get("pgm_row", [])) + list(cfg.get("pvs_row", [])):
                if s and s not in self.manager.receivers:
                    self.manager.subscribe(s)
        self._refresh_source_grid(sources)
        self.status_bar.set_status("Ряды источников обновлены")

    def _refresh_source_grid(self, sources):
        """Раскладывает источники по полосам PGM / PVS / другие (стиль ATEM)."""
        if isinstance(sources, dict):
            names = list(sources.keys())
        else:
            names = [s if isinstance(s, str) else getattr(s, "source_name", str(s))
                     for s in (sources or [])]
        pgm_cfg = self.source_config.get("pgm_row", [])
        pvs_cfg = self.source_config.get("pvs_row", [])
        pgm = [n for n in names if n in pgm_cfg]
        pvs = [n for n in names if n in pvs_cfg and n not in pgm_cfg]
        other = [n for n in names if n not in pgm_cfg and n not in pvs_cfg]

        self.pgm_strip.update_sources(pgm, active=self.program_source)
        self.pvs_strip.update_sources(pvs, active=self.preview_source)
        self.other_strip.update_sources(other)

    def _on_source_selected(self, name, as_program=False, as_preview=False):
        """Выбор источника с указанием сцены."""
        # Останавливаем старые loop'ы
        self._stop_program_loop()
        self._stop_preview_loop()

        old_preview = self.preview_source

        if as_program:
            # Добавляем в Program
            self.program_source = name
            # Preview = старый Preview если был, иначе тот же источник
            if not self.preview_source:
                self.preview_source = name
            self.status_bar.set_status(f"PGM → {name.split('.')[-1]}")

        elif as_preview:
            # Добавляем в Preview
            self.preview_source = name
            # Если Program пустой — тоже показываем
            if not self.program_source:
                self.program_source = name
            self.status_bar.set_status(f"PVS → {name.split('.')[-1]} (нажмите CUT)")

        else:
            # Клик без кнопки — добавляем в Preview
            self.preview_source = name
            if not self.program_source:
                self.program_source = name
            self.status_bar.set_status(f"PVS → {name.split('.')[-1]} (нажмите CUT)")

        # Приводим подписки в соответствие с текущим Program/Preview
        # и настроенными рядами (subscribe идемпотентен).
        needed = {s for s in (self.program_source, self.preview_source) if s}
        needed |= {s for s in self.source_config.get("pgm_row", []) if s}
        needed |= {s for s in self.source_config.get("pvs_row", []) if s}
        if isinstance(self.manager, RealNDIManager):
            if old_preview and old_preview not in needed:
                self.manager.unsubscribe(old_preview)
            for s in needed:
                self.manager.subscribe(s)

        # Мониторы
        if self.program_source:
            self.program_monitor.set_source_name(self.program_source)
            self.program_monitor.status_indicator.configure(bg=VMixColors.PROGRAM)
            self._start_program_loop(self.program_source)
        if self.preview_source:
            self.preview_monitor.set_source_name(self.preview_source)
            self.preview_monitor.status_indicator.configure(bg=VMixColors.PREVIEW)
            self._start_preview_loop(self.preview_source)

        sources = self.manager.get_sources()
        
        # Обновляем метрики
        update_metrics(
            ndi_sources=sources,
            program_source=self.program_source,
            preview_source=self.preview_source,
        )
        
        self._refresh_source_grid(sources)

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
        self._refresh_source_grid(sources)
        
        self.status_bar.set_status(
            f"CUT: {old_program.split('.')[-1] if old_program else 'null'} → {self.program_source.split('.')[-1]}"
        )

    def _on_fade(self):
        self._on_cut()

    def _cycle_source(self, direction: int = 1):
        """
        Переключает источник в Preview.
        
        Args:
            direction: -1 (назад) или 1 (вперёд)
        """
        sources = self.manager.get_sources()
        if not sources or len(sources) < 2:
            return
        
        # Нормализуем список имён (dict или list)
        if isinstance(sources, dict):
            names = list(sources.keys())
        else:
            names = [s.source_name if hasattr(s, 'source_name') else str(s) for s in sources]
        
        # Находим текущий источник в списке
        current_index = -1
        for i, name in enumerate(names):
            if name == self.preview_source:
                current_index = i
                break
        
        # Вычисляем новый индекс
        new_index = current_index + direction
        if new_index < 0:
            new_index = len(names) - 1
        elif new_index >= len(names):
            new_index = 0
        
        # Переключаем на новый источник
        new_source = names[new_index]
        self._on_source_selected(new_source, as_preview=True)
        self.status_bar.set_status(
            f"FIFINE: {new_source.split('.')[-1]} (PVS)"
        )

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
                record_frame_metrics()
            self._program_frame_id = self.root.after(33, update)
        update()

    def _start_preview_loop(self, source_name):
        def update():
            frame = self.manager.get_frame(source_name)
            if frame:
                self.preview_monitor.set_frame(frame)
                record_frame_metrics()
            self._preview_frame_id = self.root.after(33, update)
        update()

    def _start_demo(self):
        self.status_bar.set_status("DEMO режим — запущен")

    def _start_real(self):
        try:
            # initialize() идемпотентен — повторный вызов безопасен,
            # но источник поиска уже запущен в __init__
            self.manager.initialize()
            import time
            
            # Ждём 15 секунд для поиска источников (было 5)
            print("LIVE: Ожидание NDI источников...")
            for i in range(30):  # 15 секунд (30 * 0.5с)
                sources = self.manager.get_sources()
                if sources:
                    print(f"LIVE: найдено источников={len(sources)}")
                    break
                if i % 6 == 0:  # Печатаем каждые 3 секунды
                    print(f"LIVE: поиск... ({i*0.5}s)")
                time.sleep(0.5)
            
            sources = self.manager.get_sources()
            if sources:
                # Первый источник идёт в Preview
                test_name = list(sources.keys())[0]
                print(f"LIVE: тест на {test_name}...")
                recv = self.manager.subscribe(test_name)
                print(f"LIVE: subscribe returned: {recv}")
                if not recv:
                    print(f"LIVE: ERROR - receiver is None!")
                    print(f"LIVE: _source_objects keys: {list(self.manager._source_objects.keys())}")
                    print(f"LIVE: sources.keys(): {list(sources.keys())}")
                else:
                    print(f"LIVE: Receiver created OK")
                    print(f"LIVE: _recv_threads: {list(self.manager._recv_threads.keys())}")
                # Ждём первый кадр до 5 секунд (соединение с источником
                # может устанавливаться не сразу)
                frame = None
                for i in range(50):
                    frame = self.manager.get_frame(test_name)
                    if frame:
                        print("LIVE: OK — первый кадр получен")
                        break
                    time.sleep(0.1)
                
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
                    
                    self.status_bar.set_status("LIVE -> Preview готов (нажмите CUT)")
                else:
                    # NDI не отдал кадры — корректно останавливаем LIVE-менеджер
                    # (иначе его recv-потоки продолжат работу в фоне)
                    print("LIVE: ERROR — нет кадров за 5 секунд, переход в DEMO")
                    self.manager.shutdown()
                    self.manager = DemoNDIManager()
                    self.status_bar.set_status("NDI не работает -> DEMO")
            else:
                self.status_bar.set_status("NDI инициализирован, источников нет")
                
        except Exception as e:
            print(f"LIVE ERROR: {e}")
            try:
                self.manager.shutdown()
            except Exception:
                pass
            self.manager = DemoNDIManager()
            self.status_bar.set_status(f"Ошибка NDI -> DEMO")

    def _ui_update_loop(self):
        sources = self.manager.get_sources()
        
        # Обновляем метрики при каждом цикле
        update_metrics(
            ndi_sources=sources,
            program_source=self.program_source,
            preview_source=self.preview_source,
        )
        
        # Авто-назначение рядов при первом появлении источников
        # (первый → PGM, второй → PVS), если конфиг ещё пуст
        if (not self._auto_assigned and sources
                and not (self.source_config.get("pgm_row")
                         or self.source_config.get("pvs_row"))):
            names = list(sources.keys())
            if len(names) >= 2:
                self.source_config = {"pgm_row": [names[0]], "pvs_row": [names[1]]}
                save_source_config(self.source_config)
            elif names:
                self.source_config = {"pgm_row": [names[0]], "pvs_row": []}
                save_source_config(self.source_config)
            self._auto_assigned = True
        
        # Подписываемся на источники из настроенных рядов —
        # их кадры нужны для живых превью в сетке
        if isinstance(self.manager, RealNDIManager):
            row_sources = set(self.source_config.get("pgm_row", []))
            row_sources |= set(self.source_config.get("pvs_row", []))
            for s in row_sources:
                if s and s in sources and s not in self.manager.receivers:
                    self.manager.subscribe(s)
        
        self._refresh_source_grid(sources)
        
        # Живые мини-превью для плиток всех трёх полос (PGM / PVS / другие)
        for strip in (self.pgm_strip, self.pvs_strip, self.other_strip):
            for name in list(strip.tiles.keys()):
                frame = self.manager.get_frame(name)
                if frame:
                    strip.update_preview(name, frame)
        
        count = len(sources)
        mode = "LIVE" if isinstance(self.manager, RealNDIManager) else "DEMO"
        pgm = self.program_source.split(".")[-1] if self.program_source else "—"
        pvs = self.preview_source.split(".")[-1] if self.preview_source else "—"
        self.status_bar.set_status(f"{mode} | Sources: {count} | PGM: {pgm} | PVS: {pvs}")
        self.root.after(330, self._ui_update_loop)

    def _on_close(self):
        self._stop_program_loop()
        self._stop_preview_loop()
        self.manager.running = False
        if isinstance(self.manager, RealNDIManager):
            self.manager.shutdown()
        self.root.destroy()
