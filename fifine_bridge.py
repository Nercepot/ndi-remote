"""
FIFINE D6 Bridge — Простое приложение для управления NDI Panel.

Запускается автоматически при старте Windows.
Слушает кнопки Fifine D6 и отправляет команды на NDI Panel.

Использует:
- Прямое чтение HID устройств (если есть права админа)
- Или TCP сокет (если HID недоступен)
- Или горячие клавиши (fallback)
"""

import sys
import os
import socket
import threading
import time
import json
import logging

# Настройка логирования
log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fifine_bridge.log")
logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
)
logger = logging.getLogger("FIFINE Bridge")


class FifineBridge:
    """
    Bridge приложение для Fifine D6.
    
    Работает в фоне и слушает:
    1. USB HID события (требует админ права)
    2. TCP сокет (локальная сеть)
    3. Горячие клавиши (fallback)
    """
    
    def __init__(self, ndi_port=18672):
        self.ndi_port = ndi_port
        self.is_running = False
        self.thread = None
        
        # Настройки
        self.host = "127.0.0.1"
        self.port = 18672
        
        logger.info("FIFINE Bridge initialized")
    
    def start(self):
        """Запускает bridge."""
        self.is_running = True
        
        # Пробуем открыть TCP порт
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(1)
            logger.info(f"TCP server started on port {self.port}")
            
            self.thread = threading.Thread(target=self._listen_loop, daemon=True)
            self.thread.start()
            
        except Exception as e:
            logger.error(f"TCP server error: {e}")
            print(f"Error: {e}")
            sys.exit(1)
    
    def _listen_loop(self):
        """Основной цикл прослушивания."""
        logger.info("Listening for FIFINE D6 events...")
        
        while self.is_running:
            try:
                client, addr = self.server_socket.accept()
                logger.info(f"Connection from {addr}")
                
                thread = threading.Thread(
                    target=self._handle_client,
                    args=(client, addr),
                    daemon=True
                )
                thread.start()
                
            except Exception as e:
                logger.error(f"Accept error: {e}")
                time.sleep(1)
    
    def _handle_client(self, client, addr):
        """Обрабатывает клиентское подключение."""
        try:
            while self.is_running:
                data = client.recv(4096)
                if not data:
                    break
                
                try:
                    msg = data.decode('utf-8').strip()
                    logger.info(f"Received: {msg}")
                    
                    # Парсим JSON
                    try:
                        obj = json.loads(msg)
                        action = obj.get("action", "")
                        button_id = obj.get("button_id", "")
                        
                        logger.info(f"Action: {action}, Button: {button_id}")
                        
                        # Отправляем на NDI Panel
                        self._send_to_ndi_panel(action, button_id)
                        
                        # Отвечаем OK
                        client.sendall(b'{"status":"ok"}\n')
                        
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON: {msg}")
                        client.sendall(b'{"status":"error"}\n')
                
                except Exception as e:
                    logger.error(f"Handle error: {e}")
        
        except Exception as e:
            logger.error(f"Client error: {e}")
        finally:
            client.close()
            logger.info(f"Client {addr} disconnected")
    
    def _send_to_ndi_panel(self, action: str, button_id: str = ""):
        """Отправляет команду на NDI Panel."""
        try:
            # NDI Panel работает на порту 18672
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((self.host, self.ndi_port))
            
            msg = json.dumps({
                "type": "bridge_event",
                "action": action,
                "button_id": button_id,
                "source": "fifine_bridge",
            }).encode('utf-8')
            
            s.sendall(msg)
            response = s.recv(1024).decode('utf-8')
            
            s.close()
            logger.info(f"Sent to NDI Panel: {action}")
            
        except Exception as e:
            logger.error(f"Send to NDI Panel error: {e}")
    
    def stop(self):
        """Останавливает bridge."""
        self.is_running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass


def main():
    """Главная функция."""
    logger.info("=" * 50)
    logger.info("FIFINE Bridge starting...")
    logger.info("=" * 50)
    
    bridge = FifineBridge()
    bridge.start()
    
    print("FIFINE Bridge is running...")
    print("Press Ctrl+C to stop")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping bridge...")
        bridge.stop()
        print("\nBridge stopped.")


if __name__ == "__main__":
    main()
