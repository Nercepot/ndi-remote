# FIFINE D6 Control — Инструкция

## Проблема

**HotSpot StreamDock (FIFINE) НЕ поддерживает сторонние плагины!**

## Решение

**FIFINE D6 Button Mapper v2** — работает через TCP сокет.

## Как использовать

### Шаг 1: Запустите NDI Panel

```bash
cd D:\python\ndi_remote
.venv\Scripts\python.exe main.py
```

### Шаг 2: Запустите Mapper

```bash
cd D:\python\ndi_remote
.venv\Scripts\python.exe fifine_mapper.py
```

### Шаг 3: Используйте клавиатуру

**Горячие клавиши:**
```
L-Alt+1-4  → PGM 1-4 (источники в Program)
L-Alt+5    → CUT (мгновенное переключение)
L-Alt+6-9  → PVS 1-4 (источники в Preview)
L-Alt+0    → FADE (плавное переключение)
Ctrl+←     → PREV (пред. источник)
Ctrl+→     → NEXT (след. источник)
```

## Доступные команды

```json
{"action": "cut"}
{"action": "fade"}
{"action": "pgm", "button_id": "1"}
{"action": "pgm", "button_id": "2"}
{"action": "pgm", "button_id": "3"}
{"action": "pgm", "button_id": "4"}
{"action": "pvs", "button_id": "1"}
{"action": "pvs", "button_id": "2"}
{"action": "pvs", "button_id": "3"}
{"action": "pvs", "button_id": "4"}
{"action": "source_prev"}
{"action": "source_next"}
```

## Автозапуск при старте Windows

1. Создайте файл `fifine_control.bat`:
```batch
@echo off
cd /d D:\python\ndi_remote
start /MIN .venv\Scripts\python.exe main.py
timeout /t 3
start /MIN .venv\Scripts\python.exe fifine_mapper_v2.py
exit
```

2. Откройте `shell:startup`:
   - Win+R -> `shell:startup` -> Enter

3. Создайте ярлык на `fifine_control.bat`

## Архитектура

```
Команда -> TCP:18673 -> fifine_mapper_v2.py
                                 |
                                 v TCP:18672
                           NDI Panel (main.py)
```

## Файлы

| Файл | Описание |
|------|----------|
| `fifine_mapper_v2.py` | TCP сокет mapper |
| `fifine_mapper.py` | pynput mapper (требует GUI) |
| `fifine_bridge.py` | Фоновый bridge сервис |
| `config_d6.json` | Конфигурация кнопок |
| `d6_config_editor.py` | GUI редактор |
| `run_mapper.bat` | Быстрый запуск |

## Поддержка

Если что-то не работает:
1. Проверьте, что NDI Panel запущен
2. Проверьте порт 18672: `netstat -ano | findstr 18672`
3. Проверьте лог: `type fifine_bridge.log`
