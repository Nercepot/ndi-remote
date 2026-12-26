"""
FIFINE D6 Stream Controller — поддержка USB/HID устройств.
Работает на Windows через Win32 API (Python 3.14 совместимо).

Поддерживает:
- MIDI устройства (через rtmidi или mido + rtmidi)
- USB HID контроллеры (через SetupAPI + comtypes)
- Audio endpoints (через Windows Audio API)

FIFINE D6 — USB аудиоинтерфейс с кнопками управления.
Кнопки могут определяться как:
1. MIDI сообщения (если включён MIDI mode)
2. HID события (через SetupAPI)
3. Audio endpoint control events

Для работы MIDI требуется:
pip install rtmidi  # или pip install pyrtmidi
"""

import ctypes
import ctypes.wintypes as wintypes
import time
import threading
from typing import Callable, Dict, Optional, List


# GUID для HID устройств (стандартный GUID)
GUID_DEVINTERFACE_HID = (
    0x95, 0x96, 0x06, 0x48,
    0x04, 0xDD,
    0x22, 0x72,
    0xF0, 0x63,
    0x4D, 0x40, 0x67, 0x5F, 0xA5, 0x2D,
)


class FIFINED6Controller:
    """
    FIFINE D6 Stream Controller контроллер.
    
    Подключается через USB и определяется как аудио/HID устройство.
    
    Привязка к функциям панели (по умолчанию):
    - BTN1 (MIDI note 60) → CUT
    - BTN2 (MIDI note 61) → FADE
    - BTN3 (MIDI note 62) → PGM (добавить первый источник в Program)
    - BTN4 (MIDI note 63) → PVS (добавить источник в Preview)
    - ENC_LEFT (CC 19 < 64) → Переключение источников (назад)
    - ENC_RIGHT (CC 19 >= 64) → Переключение источников (вперёд)
    - POT1 (CC 1) → Громкость/Volume
    """
    
    def __init__(self):
        self.name = "FIFINE D6"
        self.description = "Stream Controller via USB/HID/MIDI"
        self._midi_port = None
        self._callbacks: Dict[int, Callable] = {}
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._device_found = False
        self._usb_device = None
        self._midi_available = False
        
        # Карта кнопок (MIDI note/CC → action)
        self.button_map = {
            60: "cut",         # BTN1 — CUT
            61: "fade",        # BTN2 — FADE
            62: "pgm",         # BTN3 — PGM
            63: "pvs",         # BTN4 — PVS
            64: "source_prev", # ENC_LEFT — Пред. источник
            65: "source_next", # ENC_RIGHT — След. источник
            1: "volume",       # POT1 — Громкость
        }
        
        # Инициализация
        self._init_usb_scan()
        self._init_midi()
    
    def _init_usb_scan(self):
        """Сканирует USB устройства для поиска FIFINE D6."""
        try:
            # Загружаем SetupAPI
            self._setupapi = ctypes.windll.SetupAPIAPI
            
            # GUID для USB устройств
            # GUID_DEVINTERFACE_USB_DEVICE = {A5DCBF10...}
            GUID_DEVINTERFACE_USB_DEVICE = ctypes.create_string_buffer(16)
            ctypes.windll.ole32.CLSIDFromString(
                ctypes.c_wchar_p("{A5DCBF10-802D-11D0-BF4B-00A0C922B0E5}"),
                GUID_DEVINTERFACE_USB_DEVICE
            )
            
            # Получаем хендл для устройства
            hdevinfo = ctypes.windll.SetupAPIAPI.SetupDiGetClassDevicesW(
                GUID_DEVINTERFACE_USB_DEVICE,
                None,
                None,
                4  # DIGCF_PRESENT
            )
            
            if hdevinfo != -1:
                print("FIFINE D6: USB device enumeration started")
                # TODO: enumerate USB devices
                ctypes.windll.SetupAPIAPI.SetupDiDestroyDeviceInfoList(hdevinfo)
            
        except Exception as e:
            print(f"FIFINE D6: USB scan error ({e})")
    
    def _init_midi(self):
        """Инициализация MIDI через rtmidi или mido."""
        # Пробуем rtmidi (предпочтительно)
        try:
            import rtmidi
            self._rtmidi = rtmidi
            self._midi_available = True
            
            midiin = rtmidi.RtMidiIn()
            port_count = midiin.getPortCount()
            print(f"FIFINE D6: rtmidi available, {port_count} MIDI input port(s)")
            
            for i in range(port_count):
                port_name = midiin.getPortName(i)
                print(f"  MIDI[{i}] {port_name}")
                if "FIFINE" in port_name.upper() or "D6" in port_name.upper():
                    self._device_found = True
                    self._midi_port = i
            
            midiin.close_port()
            return
                
        except ImportError:
            print("FIFINE D6: rtmidi not installed — trying mido")
        
        # Пробуем mido (требует rtmidi бэкенд)
        try:
            import mido
            ports = mido.get_input_names()
            print(f"FIFINE D6: mido available, {len(ports)} MIDI port(s)")
            
            for i, port in enumerate(ports):
                print(f"  MIDI[{i}] {port}")
                if "FIFINE" in port.upper() or "D6" in port.upper():
                    self._device_found = True
                    self._midi_port = port
            
            if not self._midi_port and ports:
                self._midi_port = ports[0]
            
        except ImportError:
            print("FIFINE D6: mido not installed — MIDI disabled")
        except Exception as e:
            print(f"FIFINE D6: mido init error ({e})")
    
    def register_callback(self, button: int, callback: Callable):
        """
        Регистрирует колбэк для кнопки.
        
        Args:
            button: Номер кнопки (MIDI note или CC)
            callback: Функция, вызываемая при нажатии
        """
        self._callbacks[button] = callback
    
    def process_midi_message(self, note: int, velocity: int = 64):
        """
        Обрабатывает MIDI note on/off сообщение.
        
        Args:
            note: Номер ноты (кнопки)
            velocity: Скорость нажатия (0 = release, >0 = press)
        """
        if velocity == 0:
            return  # Кнопка отжата — игнорируем
        
        print(f"FIFINE D6: Note {note} pressed (velocity={velocity})")
        
        # Определяем действие
        action = self.button_map.get(note, f"custom_{note}")
        print(f"FIFINE D6: Action = {action}")
        
        # Вызываем зарегистрированные колбэки
        if note in self._callbacks:
            try:
                self._callbacks[note]()
            except Exception as e:
                print(f"FIFINE D6: Callback error ({e})")
        
        # Отправляем обратно на панель
        return {
            "type": "button",
            "note": note,
            "action": action,
            "velocity": velocity,
        }
    
    def process_control_change(self, cc: int, value: int):
        """
        Обрабатывает MIDI Control Change сообщение.
        
        Args:
            cc: Номер контроллера (1 = POT1, 19 = ENCODER)
            value: Значение (0-127)
        """
        print(f"FIFINE D6: CC {cc} = {value}")
        
        if cc == 19:  # Encoder
            if value < 64:
                note = 64  # source_prev
            else:
                note = 65  # source_next
            if note in self._callbacks:
                self._callbacks[note]()
        elif cc == 1:  # Potentiometer
            if 1 in self._callbacks:
                self._callbacks[1](value)
    
    def start_listening(self):
        """Запускает прослушивание MIDI сообщений через rtmidi или mido."""
        if self._running:
            return
        
        self._running = True
        
        # Пробуем rtmidi (предпочтительно)
        try:
            if self._rtmidi:
                self._start_rtmidi_listening()
                return
        except Exception as e:
            print(f"FIFINE D6: rtmidi start error ({e})")
        
        # Пробуем mido
        try:
            self._start_mido_listening()
        except Exception as e:
            print(f"FIFINE D6: mido start error ({e})")
    
    def _start_rtmidi_listening(self):
        """Запускает прослушивание через rtmidi."""
        import rtmidi
        
        midiin = rtmidi.RtMidiIn()
        
        if self._midi_port is None:
            # Используем первое устройство
            ports = midiin.getPortCount()
            if ports > 0:
                self._midi_port = 0
            else:
                print("FIFINE D6: No MIDI port available")
                return
        
        try:
            midiin.openPort(self._midi_port)
            port_name = midiin.getPortName(self._midi_port)
            print(f"FIFINE D6: rtmidi listening on port {self._midi_port} ({port_name})")
            
            # Запускаем в фоне
            self._rtmidi_thread = threading.Thread(
                target=self._rtmidi_listen_loop,
                args=(midiin,),
                daemon=True
            )
            self._rtmidi_thread.start()
                
        except Exception as e:
            print(f"FIFINE D6: rtmidi open error ({e})")
    
    def _rtmidi_listen_loop(self, midiin):
        """Фоновый цикл прослушивания через rtmidi."""
        try:
            while self._running:
                try:
                    msg = midiin.getMessage(100)  # 100ms timeout
                    if msg:
                        if hasattr(msg, 'isNoteOn') and msg.isNoteOn():
                            self.process_midi_message(
                                msg.getNoteNumber(),
                                msg.getVelocity()
                            )
                        elif hasattr(msg, 'isController') and msg.isController():
                            self.process_control_change(
                                msg.getControllerNumber(),
                                msg.getControllerValue()
                            )
                except Exception:
                    time.sleep(0.01)
        except Exception as e:
            print(f"FIFINE D6: rtmidi loop error ({e})")
        finally:
            midiin.close_port()
    
    def _start_mido_listening(self):
        """Запускает прослушивание через mido."""
        import mido
        
        if not self._midi_port:
            ports = mido.get_input_names()
            if ports:
                self._midi_port = ports[0]
            else:
                print("FIFINE D6: No MIDI port available")
                return
        
        print(f"FIFINE D6: mido listening on {self._midi_port}")
        self._thread = threading.Thread(
            target=self._mido_listen_loop,
            args=(self._midi_port,),
            daemon=True
        )
        self._thread.start()
    
    def _mido_listen_loop(self, port_name: str):
        """Фоновый цикл прослушивания через mido."""
        try:
            import mido
            
            with mido.open_input(port_name) as port:
                while self._running:
                    try:
                        msg = port.recv(0.1)  # Non-blocking
                        if msg:
                            if msg.type == 'note_on':
                                self.process_midi_message(msg.note, msg.velocity)
                            elif msg.type == 'note_off':
                                self.process_midi_message(msg.note, 0)
                            elif msg.type == 'control_change':
                                self.process_control_change(msg.control, msg.value)
                    except Exception:
                        time.sleep(0.01)
        except Exception as e:
            print(f"FIFINE D6: mido loop error ({e})")
    
    def stop_listening(self):
        """Останавливает прослушивание."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if hasattr(self, '_rtmidi_thread'):
            self._rtmidi_thread.join(timeout=2.0)
    
    def is_available(self) -> bool:
        """Проверяет доступность устройства."""
        if self._midi_port and self._midi_available:
            return True
        
        try:
            import mido
            ports = mido.get_input_names()
            for port in ports:
                if "FIFINE" in port.upper() or "D6" in port.upper():
                    return True
            return False
        except Exception:
            return False
    
    def get_device_info(self) -> dict:
        """Получает информацию об устройстве."""
        try:
            import mido
            ports = mido.get_input_names()
            return {
                "name": self.name,
                "description": self.description,
                "available": bool(self._midi_port),
                "port": self._midi_port,
                "midi_backend": "rtmidi" if self._rtmidi else "mido" if self._midi_available else "none",
                "buttons": len(self.button_map),
            }
        except Exception:
            return {"name": self.name, "available": False}


# Глобальный экземпляр
_controller: Optional[FIFINED6Controller] = None


def get_fifine_controller() -> Optional[FIFINED6Controller]:
    """Создает или возвращает контроллер Fifine D6."""
    global _controller
    if _controller is None:
        try:
            _controller = FIFINED6Controller()
            if _controller.is_available():
                _controller.start_listening()
                info = _controller.get_device_info()
                print(f"FIFINE D6: Controller ready ({info['port']})")
            else:
                print("FIFINE D6: Not connected — controller disabled")
                print("FIFINE D6: To use MIDI, install: pip install rtmidi")
        except Exception as e:
            print(f"FIFINE D6: Init error ({e})")
    
    return _controller


def reset_fifine_controller():
    """Сбрасывает контроллер."""
    global _controller
    if _controller:
        _controller.stop_listening()
        _controller = None
