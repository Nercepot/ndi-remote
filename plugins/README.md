# NDI Remote — Stream Deck Plugin

Плагин для HotSpot StreamDeck (Fifine D6) управления NDI Broadcast Panel.

## Установка

1. Скопируйте плагин в папку StreamDeck:
```
D:\python\ndi_remote\plugins\com.ndi.remote.sdPlugin
  → C:\Users\admin\AppData\Roaming\HotSpot\StreamDock\plugins\com.ndi.remote.sdPlugin
```

2. Откройте HotSpot StreamDock:
   - Перейдите в "Store" или "Plugins"
   - Найдите "NDI Remote" в категории "NDI"
   - Нажмите "Install"

3. Добавьте кнопки на панель:
   - CUT — Мгновенное переключение
   - FADE — Плавное переключение
   - PGM — Добавить источник в Program
   - PVS — Добавить источник в Preview
   - PREV/NEXT — Переключение источников (Knob)

## Использование

### Кнопки (Keypad)
- **CUT** — Мгновенное переключение Preview → Program
- **FADE** — Плавное переключение (как CUT)
- **PGM** — Добавляет первый источник в Program
- **PVS** — Добавляет неактивный источник в Preview

### Колёсико (Knob)
- **PREV** — Переключение на предыдущий источник
- **NEXT** — Переключение на следующий источник

## Техническая информация

### Протокол
- TCP server на порту **18672** (localhost)
- Плагин отправляет JSON сообщения:
```json
{
  "type": "streamdeck_event",
  "action": "cut",
  "data": {
    "event": "didPress",
    "instance": 0,
    "context": "..."
  }
}
```

### Архитектура
```
Fifine D6 → HotSpot StreamDock → Plugin (NDIRemoteController.exe)
                                        ↓ TCP
                                  NDI Remote App (port 18672)
```

## Зависимости
- Python 3.14+
- NDI Remote App (запущен)
- HotSpot StreamDock (запущен)

## Лицензия
MIT
