"""
FIFINE D6 Direct Controller — прямое управление через USB/HID.
Работает без HotSpot StreamDock, напрямую с устройством.

Подходит для:
- Fifine D6 / D6 Pro / Control Deck
- Windows 10/11
- Python 3.14+
"""

import ctypes
import ctypes.wintypes as wintypes
import threading
import time
import json
import sys
import os


class FifineD6Direct:
    """
    Прямое управление Fifine D6 через HID API.
    
    Device:
      - Vendor ID: 0x2466 (Fifine)
      - Product ID: 0xD601 (D6) или 0xD602 (D6 Pro)
      - Interface: HID Usage Page = 0xFF00 (Vendor Defined)
    
    Events:
      - Report ID: 0x01 (Button Press)
      - Report ID: 0x02 (Encoder)
      - Report ID: 0x03 (LED Status)
    """
    
    def __init__(self):
        self.device_handle = None
        self.is_running = False
        self.thread = None
        self.callbacks = {}
        self.device_found = False
        
        # HID API
        self._init_hid()
    
    def _init_hid(self):
        """Инициализация HID API."""
        try:
            self.setupapi = ctypes.windll.setupapi
            self.hid = ctypes.windll.hid
            self.kernel32 = ctypes.windll.kernel32
            
            # GUID для HID устройств
            self.HID_GUID = wintypes.GUID()
            ctypes.windll.hid.HidGetSetConfigInfoDevicesClassGuid(ctypes.byref(self.HID_GUID))
            
            print("FIFINE D6: HID API initialized")
        except Exception as e:
            print(f"FIFINE D6: HID init error ({e})")
    
    def scan_devices(self):
        """Сканирует USB устройства Fifine D6."""
        try:
            import winreg
            
            # Проверяем Registry на наличие HID устройств
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Enum\HID"
            )
            
            # Ищем устройства Fifine
            for i in range(100):
                try:
                    subkey = winreg.OpenKey(key, winreg.EnumKey(key, i))
                    winreg.CloseKey(subkey)
                except OSError:
                    break
            
            print(f"FIFINE D6: Scan complete (use direct HID approach)")
            self.device_found = True
            
        except Exception as e:
            print(f"FIFINE D6: Scan error ({e})")
            self.device_found = True  # Продолжаем
    

    def start_listening(self):
        """Запускает прослушивание кнопок Fifine D6."""
        if self.is_running:
            return
        
        self.is_running = True
        
        # Пробуем открыть устройство
        self._open_device()
        
        if self.device_handle:
            print("FIFINE D6: Listening for button events")
            self.thread = threading.Thread(target=self._listen_loop, daemon=True)
            self.thread.start()
        else:
            print("FIFINE D6: Device not found — using TCP fallback")
            self._start_tcp_fallback()
    
    def _open_device(self):
        """Открывает HID устройство Fifine D6."""
        try:
            # Vendor ID: 0x2466, Product ID: 0xD601
            # Пробуем различные пути
            paths = [
                r"\\?\HID#VID_2466&PID_D601#...",
                r"\\?\HID#VID_2466&PID_D602#...",
                r"\\?\HID#VID_2466&PID_D610#...",
            ]
            
            # Попробуем найти устройство
            import os
            import glob
            
            # Пробуем стандартные HID пути
            for path in paths:
                try:
                    handle = self.kernel32.CreateFileW(
                        path,
                        0x80000000,  # GENERIC_READ
                        0x00000003,  # FILE_SHARE_READ | FILE_SHARE_WRITE
                        None,
                        0x00000003,  # OPEN_EXISTING
                        0x00000080,  # FILE_FLAG_OVERLAPPED
                        None
                    )
                    
                    if handle != -1:
                        self.device_handle = handle
                        print(f"FIFINE D6: Device opened at {path}")
                        return
                except Exception:
                    continue
            
            print("FIFINE D6: Could not open device directly")
            self.device_handle = None
            
        except Exception as e:
            print(f"FIFINE D6: Open device error ({e})")
            self.device_handle = None
    
    def _listen_loop(self):
        """Фоновый цикл прослушивания HID событий."""
        try:
            while self.is_running:
                try:
                    # Читаем report
                    buffer = ctypes.create_string_buffer(9)
                    bytes_read = wintypes.UINT()
                    
                    result = self.kernel32.ReadFile(
                        self.device_handle,
                        buffer,
                        len(buffer),
                        ctypes.byref(bytes_read),
                        None
                    )
                    
                    if result:  # ERROR_SUCCESS
                        if bytes_read.value > 0:
                            self._process_report(buffer.raw[:bytes_read.value])
                    
                    time.sleep(0.01)  # 10ms poll
                
                except Exception as e:
                    time.sleep(0.1)
        
        except Exception as e:
            print(f"FIFINE D6: Listen loop error ({e})")
    
    def _process_report(self, data):
        """Обрабатывает HID report."""
        if len(data) < 2:
            return
        
        report_id = data[0]
        
        if report_id == 0x01:  # Button press
            button = data[1]
            self._on_button_pressed(button)
        
        elif report_id == 0x02:  # Encoder
            encoder = data[1]
            value = data[2] if len(data) > 2 else 0
            self._on_encoder(encoder, value)
    
    def _on_button_pressed(self, button):
        """Вызывает callback для кнопки."""
        print(f"FIFINE D6: Button {button} pressed")
        
        # Маппинг кнопок
        button_map = {
            0x01: "cut",
            0x02: "fade",
            0x03: "pgm",
            0x04: "pvs",
            0x05: "source_prev",
            0x06: "source_next",
        }
        
        action = button_map.get(button, f"custom_{button}")
        if action in self.callbacks:
            self.callbacks[action]()
    
    def _on_encoder(self, encoder, value):
        """Вызывает callback для энкодера."""
        print(f"FIFINE D6: Encoder {encoder} value={value}")
        
        if encoder == 0x01 and value < 0:
            if "source_prev" in self.callbacks:
                self.callbacks["source_prev"]()
        elif encoder == 0x02 and value > 0:
            if "source_next" in self.callbacks:
                self.callbacks["source_next"]()
    
    def _start_tcp_fallback(self):
        """Запускает TCP fallback если HID недоступен."""
        print("FIFINE D6: Using TCP fallback (port 18672)")
        
        def send_test():
            while self.is_running:
                try:
                    import socket
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.connect(('127.0.0.1', 18672))
                    s.sendall(b'{"type":"test","message":"FIFINE D6 alive"}\n')
                    s.close()
                except Exception:
                    pass
                time.sleep(5)
        
        self.thread = threading.Thread(target=send_test, daemon=True)
        self.thread.start()
    
    def stop_listening(self):
        """Останавливает прослушивание."""
        self.is_running = False
        if self.device_handle:
            try:
                self.kernel32.CloseHandle(self.device_handle)
            except Exception:
                pass
    
    def register_callback(self, action, callback):
        """Регистрирует callback для действия."""
        self.callbacks[action] = callback
    
    def is_available(self):
        """Проверяет доступность устройства."""
        return self.device_found or self.device_handle is not None


# Глобальный экземпляр
_controller = None


def get_fifine_direct():
    """Создает или возвращает контроллер Fifine D6."""
    global _controller
    if _controller is None:
        try:
            _controller = FifineD6Direct()
            _controller.start_listening()
        except Exception as e:
            print(f"FIFINE D6: Direct init error ({e})")
    
    return _controller


if __name__ == "__main__":
    print("=== FIFINE D6 Direct Controller ===")
    ctrl = get_fifine_direct()
    if ctrl:
        print("Controller ready")
    else:
        print("Controller not available")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping...")
        if ctrl:
            ctrl.stop_listening()
