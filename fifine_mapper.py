"""
FIFINE D6 Button Mapper — Маппинг клавиатуры на кнопки устройства.

Позволяет управлять NDI Panel через клавиатуру, имитируя нажатия
кнопок Fifine D6.

Маппинг по умолчанию (настраивается в config_d6.json):
  Alt+1 → PGM 1
  Alt+2 → PGM 2
  Alt+3 → PGM 3
  Alt+4 → PGM 4
  Alt+5 → CUT
  Alt+6 → PVS 1
  Alt+7 → PVS 2
  Alt+8 → PVS 3
  Alt+9 → PVS 4
  Alt+0 → FADE
  Ctrl+← → PREV
  Ctrl+→ → NEXT

Запустите:
  python fifine_mapper.py

Или создайте ярлык с параметрами:
  python fifine_mapper.py --port 18672 --debug
"""

import sys
import os
import json
import time
import socket
import logging
from pynput import keyboard

# Настройка логирования
log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fifine_mapper.log")
logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
)
logger = logging.getLogger("FIFINE Mapper")


class FifineButtonMapper:
    """
    Маппинг клавиш клавиатуры на кнопки Fifine D6.
    
    Отправляет TCP сообщения на NDI Panel при нажатии клавиш.
    """
    
    def __init__(self, port=18672, config_file=None):
        self.port = port
        self.host = "127.0.0.1"
        self.is_running = False
        
        # Загружаем конфигурацию
        self.config = self._load_config(config_file)
        
        # Маппинг клавиш
        self.key_map = self._build_key_map()
        
        # Listener
        self.listener = None
        
        logger.info(f"FIFINE Mapper initialized (port {port})")
    
    def _load_config(self, config_file):
        """Загружает конфигурацию кнопок."""
        if not config_file:
            config_file = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "config_d6.json"
            )
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Config load error: {e}, using defaults")
            return {
                "buttons": {
                    "pgm1": {"action": "pgm", "label": "PGM 1", "source_index": 0},
                    "pgm2": {"action": "pgm", "label": "PGM 2", "source_index": 1},
                    "pgm3": {"action": "pgm", "label": "PGM 3", "source_index": 2},
                    "pgm4": {"action": "pgm", "label": "PGM 4", "source_index": 3},
                    "cut": {"action": "cut", "label": "CUT"},
                    "pvs1": {"action": "pvs", "label": "PVS 1", "source_index": 0},
                    "pvs2": {"action": "pvs", "label": "PVS 2", "source_index": 1},
                    "pvs3": {"action": "pvs", "label": "PVS 3", "source_index": 2},
                    "pvs4": {"action": "pvs", "label": "PVS 4", "source_index": 3},
                    "fade": {"action": "fade", "label": "FADE"},
                }
            }
    
    def _build_key_map(self):
        """Строит маппинг клавиш на кнопки."""
        # Маппинг клавиш — используем L-Alt вместо Alt
        key_actions = {
            (keyboard.Key.alt_l, keyboard.KeyCode(char='1')): "pgm1",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='2')): "pgm2",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='3')): "pgm3",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='4')): "pgm4",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='5')): "cut",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='6')): "pvs1",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='7')): "pvs2",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='8')): "pvs3",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='9')): "pvs4",
            (keyboard.Key.alt_l, keyboard.KeyCode(char='0')): "fade",
            (keyboard.Key.ctrl_l, keyboard.Key.left): "prev",
            (keyboard.Key.ctrl_l, keyboard.Key.right): "next",
        }
        
        return key_actions
    
    def start(self):
        """Запускает маппер."""
        self.is_running = True
        
        print("FIFINE Button Mapper started")
        print("=" * 50)
        print("Keyboard shortcuts:")
        print("  L-Alt+1..4 => PGM 1..4")
        print("  L-Alt+5    => CUT")
        print("  L-Alt+6..9 => PVS 1..4")
        print("  L-Alt+0    => FADE")
        print("  Ctrl+Left  => PREV")
        print("  Ctrl+Right => NEXT")
        print("=" * 50)
        
        # Запускаем listener
        self.listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release
        )
        self.listener.start()
        
        try:
            while self.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nStopping mapper...")
            self.stop()
    
    def stop(self):
        """Останавливает маппер."""
        self.is_running = False
        if self.listener:
            self.listener.stop()
        logger.info("Mapper stopped")
    
    def _on_press(self, key):
        """Обрабатывает нажатие клавиш."""
        try:
            # Проверяем маппинг
            if isinstance(key, tuple):
                combo = key
            else:
                combo = None
            
            if combo and combo in self.key_map:
                action_key = self.key_map[combo]
                self._send_action(action_key)
        except Exception as e:
            logger.error(f"Press error: {e}")
    
    def _on_release(self, key):
        """Обрабатывает отпускание клавиш."""
        pass
    
    def _send_action(self, action_key: str):
        """Отправляет действие на NDI Panel через TCP."""
        try:
            # Находим конфигурацию кнопки
            btn_config = self.config["buttons"].get(action_key, {})
            
            if not btn_config:
                # Fallback для prev/next
                if action_key == "prev":
                    action = "source_prev"
                elif action_key == "next":
                    action = "source_next"
                else:
                    action = action_key
                
                btn_config = {"action": action, "label": action_key.upper()}
            else:
                action = btn_config.get("action", action_key)
            
            button_id = None
            if action_key.startswith("pgm") or action_key.startswith("pvs"):
                button_id = action_key[-1]  # "1", "2", "3", "4"
            elif action_key == "cut":
                button_id = "4"
            elif action_key == "fade":
                button_id = "9"
            
            # Отправляем на NDI Panel
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((self.host, self.port))
            
            msg = json.dumps({
                "type": "bridge_event",
                "action": action,
                "button_id": button_id,
                "source": "fifine_mapper",
            }).encode('utf-8')
            
            s.sendall(msg)
            response = s.recv(1024).decode('utf-8')
            
            s.close()
            
            # Логируем
            label = btn_config.get("label", action_key)
            print(f"Mapper: {label} ({action})")
            logger.info(f"Sent: {label} (action={action}, button={button_id})")
            
        except Exception as e:
            logger.error(f"Send action error: {e}")
            print(f"Error: {e}")


def main():
    """Главная функция."""
    import argparse
    
    parser = argparse.ArgumentParser(description="FIFINE D6 Button Mapper")
    parser.add_argument("--port", type=int, default=18672, help="NDI Panel TCP port")
    parser.add_argument("--config", type=str, help="Config file path")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    args = parser.parse_args()
    
    if args.debug:
        logging.basicConfig(level=logging.DEBUG)
    
    mapper = FifineButtonMapper(port=args.port, config_file=args.config)
    
    try:
        mapper.start()
    except KeyboardInterrupt:
        mapper.stop()


if __name__ == "__main__":
    main()
