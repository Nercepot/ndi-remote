"""
FIFINE D6 Button Mapper v2 — TCP сокет версия.

Работает без pynput, через TCP сокет.
Открывает порт 18673 и слушает команды.

Использование:
  python fifine_mapper_v2.py

Затем отправляйте JSON на порт 18673:
  echo '{"action":"cut"}' | nc 127.0.0.1 18673
"""

import sys
import os
import json
import socket
import threading
import time
import logging


class FifineMapperV2:
    """TCP сокет mapper для FIFINE D6."""
    
    def __init__(self, port=18673, ndi_port=18672):
        self.port = port
        self.ndi_port = ndi_port
        self.host = "127.0.0.1"
        self.server_socket = None
        self.is_running = False
    
    def start(self):
        """Запускает TCP сервер."""
        self.is_running = True
        
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            
            print(f"FIFINE Mapper v2 started on port {self.port}")
            print("Sending JSON commands to port 18673:")
            print('  echo \'{"action":"cut"}\' | nc 127.0.0.1 18673')
            print()
            
            while self.is_running:
                try:
                    client, addr = self.server_socket.accept()
                    thread = threading.Thread(
                        target=self._handle_client,
                        args=(client, addr),
                        daemon=True
                    )
                    thread.start()
                except Exception as e:
                    print(f"Accept error: {e}")
        
        except Exception as e:
            print(f"Server error: {e}")
            sys.exit(1)
    
    def _handle_client(self, client, addr):
        """Обрабатывает клиентское подключение."""
        try:
            while self.is_running:
                data = client.recv(4096)
                if not data:
                    break
                
                try:
                    msg = data.decode('utf-8').strip()
                    print(f"Received: {msg}")
                    
                    obj = json.loads(msg)
                    action = obj.get("action", "")
                    button_id = obj.get("button_id", "")
                    
                    self._send_to_ndi(action, button_id)
                    
                    client.sendall(b'{"status":"ok"}\n')
                
                except json.JSONDecodeError as e:
                    print(f"Invalid JSON: {e}")
                    client.sendall(b'{"status":"error"}\n')
        
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            client.close()
    
    def _send_to_ndi(self, action: str, button_id: str = ""):
        """Отправляет команду на NDI Panel."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((self.host, self.ndi_port))
            
            msg = json.dumps({
                "type": "bridge_event",
                "action": action,
                "button_id": button_id,
                "source": "fifine_mapper_v2",
            }).encode('utf-8')
            
            s.sendall(msg)
            response = s.recv(1024).decode('utf-8')
            
            s.close()
            print(f"Sent to NDI Panel: {action} (button {button_id})")
        
        except Exception as e:
            print(f"Send error: {e}")
    
    def stop(self):
        """Останавливает сервер."""
        self.is_running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass


def main():
    """Главная функция."""
    mapper = FifineMapperV2(port=18673)
    
    try:
        mapper.start()
    except KeyboardInterrupt:
        print("\nStopping mapper...")
        mapper.stop()


if __name__ == "__main__":
    main()
