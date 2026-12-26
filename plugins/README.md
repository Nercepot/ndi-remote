# NDI Remote — плагин FIFINE D6 (HotSpot StreamDock)

Плагин для управления NDI Remote с кнопок FIFINE D6 через приложение
**fifine Control Deck** (HotSpot StreamDock, формат плагинов Elgato Stream
Deck SDK v2).

## Как это работает

```
FIFINE D6 → fifine Control Deck (плагин SDK v2, HTML/JS)
                    │ WebSocket (внутренний)
                    ▼
             plugin.js → HTTP POST http://127.0.0.1:18680/action
                    ▼
             NDI Remote App (сервер метрик, порт 18680)
```

Приложение NDI Remote предоставляет:

| Эндпоинт | Метод | Назначение |
|---|---|---|
| `/health` | GET | Проверка доступности |
| `/sources` | GET | Список NDI-источников, текущие PGM/PVS |
| `/config` | GET | Конфигурация кнопок |
| `/action` | POST | Действие кнопки: `{"action": "cut", "source": "..."}` |

Действия: `cut`, `fade`, `pgm`, `pvs`, `prev`, `next`, `volume`.

## Установка

1. Скопируйте папку плагина:
   ```
   D:\python\ndi_remote\plugins\com.ndi.remote.sdPlugin
     → %APPDATA%\HotSpot\StreamDock\plugins\com.ndi.remote.sdPlugin
   ```

2. Перезапустите **fifine Control Deck** (плагин сканируется при старте).

3. В приложении откройте категорию **NDI Remote** и перетащите нужное
   действие на кнопку D6:
   - **CUT** — мгновенный переход
   - **FADE** — плавный переход
   - **PGM** — источник в Program (в настройках кнопки выберите источник)
   - **PVS** — источник в Preview
   - **Источник назад / вперёд** — переключение источников

4. Для кнопок PGM/PVS откройте настройки кнопки (шестерёнка) — там
   доступен выпадающий список NDI-источников (данные из `/sources`).

## Требования

- Запущенное приложение NDI Remote (`main.py`) — сервер метрик на 18680
- fifine Control Deck v3.10+ (SDK v2)

## Структура плагина

```
com.ndi.remote.sdPlugin/
  manifest.json    — описание действий (SDKVersion 2, CodePath: index.html)
  index.html       — страница плагина (хост внедряет connectElgatoStreamDeckSocket)
  plugin.js        — WebSocket-протокол + HTTP-действия
  index_pi.html    — Property Inspector (выбор источника)
  index_pi.js      — логика PI (хост вызывает connectSocket)
  static/images/   — иконки действий
```

## Отладка

- `GET http://127.0.0.1:18680/health` — приложение живо?
- `GET http://127.0.0.1:18680/sources` — видны ли источники?
- `POST /action {"action":"cut"}` — должно вернуть `{"status":"ok"}`
- Логи приложения: `app_fix_err.log`, строки `APP: plugin action ...`

## Лицензия

MIT
