"""
NDI Remote Stream Deck Plugin Controller v2.
Работает со Stream Deck SDK v2 (HotSpot StreamDock, Elgato Stream Deck).

Stream Deck SDK v2 передаёт события:
- Через process.argv: [event_type, data_json, context, instance, action_uuid]
- Или через stdin: JSON строка

Usage:
  NDIRemoteController.exe <event_type> <data_json> [context] [instance] [action_uuid]
"""

import sys
import os
import json
import socket


def send_to_ndi_remote(action: str, data: dict = None):
    """Отправляет действие на NDI Remote приложение через TCP."""
    host = "127.0.0.1"
    port = 18672
    
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(2)
            s.connect((host, port))
            message = json.dumps({
                "type": "streamdeck_event",
                "action": action,
                "data": data or {},
            }).encode('utf-8')
            s.sendall(message)
            print(f"OK: {action}")
    except Exception as e:
        print(f"Error connecting to NDI Remote: {e}")


def handle_streamdeck_event(event_type: str, data: dict):
    """
    Обрабатывает событие от Stream Deck SDK v2.
    
    Args:
        event_type: Тип события
        data: Словарь с данными события
    """
    action_uuid = data.get("action", {}).get("UUID", "") or data.get("actionUUID", "")
    context = data.get("context", "")
    instance = data.get("instance", 0)
    
    # Маппинг UUID -> action name
    action_map = {
        "com.ndi.remote.action.cut": "cut",
        "com.ndi.remote.action.fade": "fade",
        "com.ndi.remote.action.pgm": "pgm",
        "com.ndi.remote.action.pvs": "pvs",
        "com.ndi.remote.action.prev": "source_prev",
        "com.ndi.remote.action.next": "source_next",
    }
    
    action_name = action_map.get(action_uuid, "unknown")
    
    if event_type in ("didPress", "didRelease", "touchEvent"):
        send_to_ndi_remote(action_name, {
            "event": event_type,
            "instance": instance,
            "context": context,
        })
    elif event_type == "valueDelayedChanged":
        value = data.get("newValue", data.get("value", 0))
        send_to_ndi_remote(f"knob_{action_name}", {
            "value": value,
            "instance": instance,
        })
    
    # Отвечаем на событие (обязательно для Stream Deck)
    print("OK", flush=True)


def main():
    """Главная функция плагина."""
    # Stream Deck SDK v2 передаёт аргументы через argv
    if len(sys.argv) >= 3:
        event_type = sys.argv[1]
        
        # Пытаемся распарсить JSON данные
        try:
            data = json.loads(sys.argv[2])
        except json.JSONDecodeError:
            data = {}
        
        handle_streamdeck_event(event_type, data)
    elif len(sys.argv) >= 2:
        # Fallback: просто событие
        event_type = sys.argv[1]
        handle_streamdeck_event(event_type, {})
    else:
        print("Usage: NDIRemoteController.exe <event_type> <data_json>", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
