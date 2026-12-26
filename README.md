# NDI Broadcast Panel (vMix Style)

Профессиональная панель управления NDI-источниками в стиле видеосвитчера vMix.

## Возможности

- 🔍 **Автоматический поиск** NDI источников в сети
- 📺 **Раскладка ATEM** — два монитора бок о бок: PROGRAM (красный) слева, PREVIEW (оранжевый) справа
- 🎛️ **Полосы источников под мониторами** — плитки с живым видео-превью: PGM-ряд под PROGRAM (клик — сразу в эфир), PVS-ряд под PREVIEW (клик — в предпросмотр)
- 🖥️ **vMix дизайн** — профессиональный тёмный интерфейс видеосвитчера
- ⚡ **Видеоускорение** — GPU acceleration (NVIDIA CUDA + AMD/Intel OpenCL)
- ⚙️ **Настройка рядов** — кнопка ⚙ в тулбаре открывает диалог назначения источников в PGM/PVS-ряды (сохраняется в `config_sources.json`)
- 🔄 **CUT/FADE** — мгновенное или плавное переключение
- 📡 **Полоса «ДРУГИЕ»** — источники, не назначенные в ряды; клик — в предпросмотр
- 🎬 **Первый источник в Preview** — автоматически при запуске
- ⚙️ **Автоматическое переключение** LIVE/DEMO режимов
- 📊 **HTTP-мониторинг** — `/health`, `/metrics`, `/issues`, `/log` на порту 18680
- 🖼️ **Адаптивный рендер** — видео и рамка мониторов подстраиваются под размер окна

## Режимы работы

### LIVE режим

Работает с реальными NDI-источниками через `ndi-python` библиотеку.

**Требования:**
- [NDI Tools 6.x](https://ndi.video/tools/)
- `ndi-python==6.3.2.6`
- Pillow и numpy

**Поддерживаемые форматы кадров:**
- `FOURCC_VIDEO_TYPE_UYVY` — конвертация через numpy/OpenCL (UYVY → RGB)
- `FOURCC_VIDEO_TYPE_BGRA` — прямо в PIL RGBA
- `FOURCC_VIDEO_TYPE_RGBA` — прямо в PIL RGBA
- `FOURCC_VIDEO_TYPE_RGBX` / `BGRX` — конвертация в RGBA

### DEMO режим

Автоматически активируется если NDI Runtime не установлен или источников не найдено.

## Установка

### 1. Установка NDI Tools

Скачайте и установите [NDI Tools](https://ndi.video/tools/) с официального сайта.

### 2. Установка Python зависимостей

```bash
cd D:\python\ndi_remote
.venv\Scripts\python.exe -m pip install ndi-python Pillow numpy
```

### 3. Установка GPU ускорителей (опционально)

**Обязательные библиотеки:**
```bash
pip install numpy Pillow
```

**GPU ускорители:**
```bash
# Установка ВСЕХ ускорителей (рекомендуется)
pip install pycuda pyopencl

# Или по отдельности:

# NVIDIA GPU — pycuda (требует CUDA Toolkit)
pip install pycuda

# AMD/Intel/NVIDIA GPU — pyopencl (универсальный)
pip install pyopencl
```

**Проверка установки:**
```bash
# Тест видеоускорителя
python test_accelerator.py

# Ожидаемый вывод:
# GPU: NVIDIA GeForce RTX 3070 Ti
# OpenCL: Yes
# Accelerator: OpenCL или CPU
```

### 4. Запуск

```powershell
cd D:\python\ndi_remote
.venv\Scripts\python.exe main.py
```

## HTTP-мониторинг

Встроенный HTTP-сервер (порт **18680**) для контроля состояния приложения:

| Эндпоинт | Описание |
|----------|----------|
| `GET /health` | Здоровье системы: `{"status": "ok", "uptime": ...}` |
| `GET /metrics` | Все метрики: FPS, источники, GPU, диск, аптайм |
| `GET /issues` | Проблемы и рекомендации (ошибки, предупреждения) |
| `GET /log?lines=50` | Последние строки логов |

Пример проверки:

```powershell
Invoke-WebRequest http://127.0.0.1:18680/health -UseBasicParsing
curl http://127.0.0.1:18680/metrics
```

## Интерфейс vMix

```
┌────────────────────────────────────────────────────┐
│  🎛️ NDI Broadcast Panel (vMix)       ● LIVE       │ ← Toolbar
├──────────────────────┬─────────────────────────────┤
│                      │                             │
│   PROGRAM [🔴]       │   PREVIEW [🟠]              │
│   (в эфире)          │   (готово к переключению)   │
│   1920x1080          │   1920x1080                 │
│                      │                             │
├──────────────────────┴─────────────────────────────┤
│          [CUT]                 [FADE]              │ ← Кнопки
├────────────────────────────────────────────────────┤
│  📡 NDI Источники                                  │
│  ┌────────┐  ┌────────┐  ┌────────┐              │
│  │Mini-   │  │Mini-   │  │Mini-   │              │
│  │Preview │  │Preview │  │Preview │              │
│  │Source1 │  │Source2 │  │Source3 │              │
│  │ PGM PVS│  │ PGM PVS│  │ PGM PVS│              │
│  └────────┘  └────────┘  └────────┘              │
├────────────────────────────────────────────────────┤
│  LIVE | Sources: 3 | PGM: Source 1 | PVS: —        │ ← Status
└────────────────────────────────────────────────────┘
```

### Элементы интерфейса

| Элемент | Описание |
|---------|----------|
| **Program (PGM)** | Красный индикатор — что транслируется |
| **Preview (PVS)** | Оранжевый индикатор — готово к переключению |
| **PGM кнопка** | Добавляет источник в Program |
| **PVS кнопка** | Добавляет источник в Preview |
| **Mini-Preview** | 160x90 превью видео источника |
| **CUT** | Мгновенное переключение Preview → Program |
| **FADE** | Плавное переключение (заглушка) |

### Управление

| Действие | Результат |
|----------|-----------|
| Клик по источнику | Добавляет в Preview |
| PVS кнопка | Добавляет в Preview |
| PGM кнопка | Добавляет в Program |
| CUT | Preview → Program, старый Program → Preview |
| FADE | Плавное (как CUT) |

### Поведение при запуске

1. Первый найденный источник автоматически идёт в **Preview**
2. Если Program пустой — тот же источник показывается и на Program
3. Оба монитора обновляются параллельно в реальном времени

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
.venv\Scripts\python.exe fifine_mapper_v2.py
```

### Шаг 3: Отправляйте команды

**Вариант A — Python:**
```python
import socket, json

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(('127.0.0.1', 18673))
s.sendall(json.dumps({'action': 'cut'}).encode())
print(s.recv(1024).decode())
s.close()
```

**Вариант B — Telnet:**
```bash
# Установите Telnet Client:
# Windows Features -> Turn Windows features on or off -> Telnet Client

telnet 127.0.0.1 18673
{"action":"cut"}
{"action":"pgm","button_id":"1"}
```

**Вариант C — PowerShell:**
```powershell
$w = New-Object system.Net.Sockets.WebClient
$w.UploadString('127.0.0.1:18673', '{"action":"cut"}')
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

### Протокол TCP

Сервер работает на порту **18672** (localhost).

**Формат сообщения:**
```json
{
  "type": "streamdeck_event",
  "action": "cut",
  "data": {
    "event": "didPress",
    "instance": 0
  }
}
```

**Доступные actions:**
- `cut` — Мгновенное переключение
- `fade` — Плавное переключение
- `pgm` — Добавить в Program
- `pvs` — Добавить в Preview
- `source_prev` — Пред. источник
- `source_next` — След. источник
- `knob_*` — Поворот энкодера

### Архитектура

```
Fifine D6 → HotSpot StreamDeck → Plugin (TCP client)
                                  ↓ TCP:18672
                            NDI Remote App (TCP server)
```

### Установка зависимостей

```bash
cd D:\python\ndi_remote
.venv\Scripts\python.exe -m pip install websockets
```

### Консольный вывод

```
FIFINE D6: Using Stream Deck plugin approach
FIFINE D6: Using Stream Deck plugin (TCP on port 18672)
FIFINE D6: Controller ready (TCP server on port 18672)
NDI Remote: TCP server started on port 18672
NDI Remote: Connection from ('127.0.0.1', 58468)
NDI Remote: Received from ('127.0.0.1', 58468): {"type": "streamdeck_event", ...}
NDI Remote: CUT
```

## Структура проекта

```
ndi_remote/
├── main.py                  # Точка входа (глобальный перехватчик исключений)
├── app.py                   # vMix Panel приложение
├── config.py                # Настройки и темы
├── config_d6.json           # FIFINE D6 кнопка конфигурация
├── d6_config_editor.py      # GUI редактор конфигурации
├── edit_d6_config.bat       # Лаунчер редактора
├── color_utils.py           # Конвертация UYVY → RGB
├── ndi_manager.py           # NDI менеджеры (LIVE/DEMO)
├── metrics.py               # HTTP-мониторинг (порт 18680)
├── fifine_controller.py     # FIFINE D6 контроллер (TCP-сервер, порт 18672)
├── fifine_mapper.py         # pynput mapper (требует GUI)
├── fifine_mapper_v2.py      # TCP socket mapper
├── fifine_bridge.py         # Фоновый bridge сервис
├── agent_report.py          # Агрегированный отчёт
├── ai_operator.py           # AI-оператор сессии
├── shot_app_window.py       # Скриншот окна приложения (для отладки UI)
├── test_accelerator.py      # Тест видеоускорителя
├── run.bat / run_mapper.bat # Быстрый запуск
├── FIFINE_CONTROL.md        # Инструкция FIFINE D6
├── video_accelerator/       # Видеоускоритель
│   ├── __init__.py          # Фабрика ускорителей
│   ├── base.py              # Базовый интерфейс
│   ├── cpu.py               # CPU (NumPy + PIL)
│   ├── cuda.py              # NVIDIA CUDA
│   ├── opencl.py            # AMD/Intel/NVIDIA OpenCL (UYVY→RGB ядро)
│   └── detect.py            # Детект железа
├── plugins/
│   └── com.ndi.remote.sdPlugin/  # Stream Deck плагин
│       ├── manifest.json    # Описание плагина
│       ├── NDIRemoteController.py  # Контроллер
│       ├── index_pi.html    # PropertyInspector
│       └── static/images/   # Иконки
├── ui/
│   ├── v_mix_panel.py       # vMix Panel компоненты (мониторы, тулбар)
│   ├── broadcast_panel.py   # Панель вещания
│   ├── obs_design.py        # OBS-стили
│   ├── panels.py            # Панели
│   └── widgets.py           # Виджеты
├── requirements.txt         # Зависимости
└── README.md                # Документация
```

> В корне также есть вспомогательные скрипты диагностики (`test_*.py`, `diag_*.py`, `check_*.py`, `debug_*.py`) — они не входят в основной поток приложения.

## Зависимости

- Python 3.14+
- ndi-python 6.3.2.6 (опционально для LIVE режима)
- Pillow (для отображения кадров)
- numpy (для конвертации UYVY → RGB)
- pycuda (опционально, для NVIDIA GPU ускорения)
- pyopencl (опционально, для AMD/Intel GPU ускорения)
- tkinter (встроен в Python)

## Видеоускорение

### Поддерживаемые GPU

| Производитель | Ускоритель | Пакет | Установка |
|---------------|------------|-------|-----------|
| NVIDIA | CUDA | `pycuda` | `pip install pycuda` |
| NVIDIA | OpenCL | `pyopencl` | `pip install pyopencl` |
| AMD | OpenCL | `pyopencl` | `pip install pyopencl` |
| Intel | OpenCL | `pyopencl` | `pip install pyopencl` |
| Любой | CPU | numpy+pil | Встроен |

### Установка

**Быстрая установка всех ускорителей:**
```bash
pip install pycuda pyopencl
```

**Или по отдельности:**
```bash
# Только CPU (работает всегда)
pip install numpy Pillow

# Только OpenCL (универсальный)
pip install pyopencl

# Только CUDA (только NVIDIA, требует CUDA Toolkit)
pip install pycuda
```

### Автоматический выбор

При запуске система автоматически выбирает ускоритель:

```bash
python main.py
```

**Порядок приоритета:**
1. CUDA (если NVIDIA GPU + pycuda установлен)
2. OpenCL (если GPU + pyopencl установлен)
3. CPU (fallback — всегда работает)

**Ручной выбор через переменные окружения:**
```bash
# Принудительный CPU
NDI_ACCELERATOR=cpu python main.py

# Принудительный OpenCL
NDI_ACCELERATOR=opencl python main.py

# Принудительный CUDA
NDI_ACCELERATOR=cuda python main.py
```

### Тестирование

```bash
# Тест видеоускорителя
python test_accelerator.py

# Ожидаемый вывод:
# GPU: NVIDIA GeForce RTX 3070 Ti
# OpenCL: Yes
# Accelerator: OpenCL (или CPU если GPU не найден)
# Convert result: (480, 640, 3)
```

### Известные проблемы

**pycuda на Python 3.14:**
- Ошибка: `module 'pycuda.driver' has no attribute 'device_count'`
- Причина: pycuda 2026.1 несовместима с Python 3.14
- Решение: Используйте OpenCL вместо CUDA (проверено: RTX 3070 Ti, ~40 fps)

**Нюансы NDI:**
- `FRAME_TYPE_NONE` — штатное состояние простоя, не ошибка
- `video_frame.data` — валиден только до `recv_free_video_v2`; всегда делайте `np.ascontiguousarray(...)` перед конвертацией
- Stride кадра нужно учитывать (`np.ascontiguousarray` решает проблему)

### Консольный вывод

```
=== Hardware Detection ===
GPU detection error: module 'pycuda.driver' has no attribute 'device_count'
OpenCL GPUs: 1 found
  - NVIDIA CUDA: NVIDIA GeForce RTX 3070 Ti
CPU: Intel64 Family 6 Model 151 Stepping 2, GenuineIntel (16 cores, SIMD: SSE2, SSE3, AVX, FMA4, AVX2)
GPU: Yes
CPU: 16 cores
==========================

VideoAccelerator: Using OpenCL (GPU acceleration via OpenCL)
```

**Или CPU fallback:**
```
VideoAccelerator: Using CPU (Optimized NumPy + PIL (SIMD))
Accelerator: CPU
Convert result: (480, 640, 3)
```

## Технические детали

### Конвертация UYVY в RGB

NDI источники транслируют видео в формате UYVY (4:2:2 chroma subsampling).
Данные приходят в numpy array формы `(height, width, 2)`:
- `Col0` чётные столбцы — U (хрома)
- `Col0` нечётные столбцы — V (хрома)
- `Col1` — Y (яркость для всех пикселей)

**Правильная конвертация:**

```python
import numpy as np

# Извлекаем каналы
y = data[:, :, 1].astype(np.float64)
u = data[:, ::2, 0].astype(np.float64)  # (h, w/2)
v = data[:, 1::2, 0].astype(np.float64)  # (h, w/2)

# Повторяем U и V для каждого пикселя (4:2:2)
u_full = np.repeat(u, 2, axis=1)  # (h, w)
v_full = np.repeat(v, 2, axis=1)  # (h, w)

# ITU-R BT.601 YUV → RGB
r = np.clip(y + 1.402 * (v_full - 128), 0, 255).astype(np.uint8)
g = np.clip(y - 0.344136 * (u_full - 128) - 0.714136 * (v_full - 128), 0, 255).astype(np.uint8)
b = np.clip(y + 1.772 * (u_full - 128), 0, 255).astype(np.uint8)

rgb = np.stack([r, g, b], axis=-1)
```

**Ключевые моменты:**
- U и V разделяются из чётных/нечётных столбцов `col0`
- Повторяются для каждого пикселя в паре (4:2:2 subsampling)
- Формула ITU-R BT.601 для точных цветов
- Без интерполяции (она искажает цвета)
- Видеоускоритель автоматически выбирает GPU/CPU

### Архитектура vMix Panel

1. **Finder Thread** — фоновый поиск NDI источников
2. **Receiver** — создаётся через `ndi.recv_create_v3(settings)`
3. **Recv Thread** — фоновый захват кадров (~40 fps), без авто-рестарта зомби-потоков
4. **Frame Cache** — `get_frame()` отдаёт свежий кадр из `_last_frames`-кэша (приоритет над очередью, чтобы Program и Preview не отставали друг от друга)
5. **UI Updates** — кадры доставляются в Tkinter-поток через `root.after` (потокобезопасно)
6. **Dual Monitor** — оба монитора (Program/Preview) обновляются параллельно
7. **PGM/PVS Buttons** — выбор сцены для каждого источника
8. **CUT/FADE** — переключение сцен с управлением потоками
9. **Video Accelerator** — GPU/CPU ускорение конвертации (OpenCL-ядро UYVY→RGB проверено бит-в-бит против CPU)
10. **Адаптивный рендер** — `_draw_chrome()` перерисовывает рамку/заголовок/плейсхолдер под текущий размер, `_draw_video()` масштабирует видео по правилу «contain» с отступами; `create_image(anchor="nw")` — координаты трактуются как левый верхний угол
11. **TCP Server** — порт 18672 для Stream Deck плагина
12. **HTTP-мониторинг** — порт 18680 (`metrics.py`)

### Видеоускоритель архитектура

```python
from video_accelerator import get_accelerator

# Автоматический выбор
acc = get_accelerator()  # CUDA → OpenCL → CPU

# Использование
rgb = acc.convert_yuv_to_rgb(yuv_data, width, height)
resized = acc.resize(img, width, height)
```

### Выбор сцены (PGM/PVS)

```python
def on_source_selected(self, name, as_program=False, as_preview=False):
    if as_program:
        # Добавляем в Program
        self.program_source = name
        self.manager.subscribe(name)
        self._start_program_loop(name)
        
        if not self.preview_source:
            self.preview_source = name
            self._start_preview_loop(name)
    
    elif as_preview:
        # Добавляем в Preview
        self.preview_source = name
        self.manager.subscribe(name)
        self._start_preview_loop(name)
```

### Переключение сцен (CUT)

```python
def on_cut(self):
    # Останавливаем оба loop'а
    self._stop_program_loop()
    self._stop_preview_loop()
    
    # Program = Preview
    self.program_source = self.preview_source
    self.manager.subscribe(self.program_source)
    self._start_program_loop(self.program_source)
    
    # Старый Program → Preview
    if old_program:
        self.preview_source = old_program
        self.manager.subscribe(old_program)
        self._start_preview_loop(old_program)
```

## Использование ndi-python

```python
import NDIlib as ndi

# Инициализация
ndi.initialize()
find = ndi.find_create_v2()

# Поиск источников
ndi.find_wait_for_sources(find, 250)
sources = ndi.find_get_current_sources(find)

# Создание приёмника
src = sources[0]
settings = ndi.RecvCreateV3(src)
recv = ndi.recv_create_v3(settings)

# Захват кадров
frame_type, video_frame, audio_frame, meta_frame = \
    ndi.recv_capture_v3(recv, 100, True, True, True)

# Освобождение
ndi.recv_free_video_v2(recv, video_frame)

# Уничтожение
ndi.recv_destroy(recv)
ndi.find_destroy(find)
ndi.destroy()
```

## Совместимость

- Windows 10/11
- Python 3.14+
- NDI Tools 6.x
- NVIDIA CUDA 11+ (опционально)
- AMD/Intel OpenCL 2.0+ (опционально)
- NDI форматы: BGRA, RGBA, UYVY, RGBX, BGRX

## История исправлений

### 27.12.2026
- **Исправлено:** видео отображалось в ~1/2 размера в левом верхнем углу — `create_image()` трактует координаты как центр изображения; добавлен `anchor="nw"`
- **Исправлено:** рамка/заголовок/плейсхолдер «Нет сигнала» рисовались один раз в фиксированных координатах 640x360 — добавлен `_draw_chrome()`, перерисовка при каждом `<Configure>`
- **Исправлено:** OpenCL-ядро UYVY→RGB переписано, результат совпадает с CPU бит-в-бит; учтён stride кадра
- **Исправлено:** зомби-рестарт потоков приёма убран; `FRAME_TYPE_NONE` — штатное состояние простоя
- **Добавлено:** HTTP-мониторинг (`metrics.py`, порт 18680)
- **Добавлено:** глобальный `sys.excepthook` в `main.py` — необработанные исключения пишутся в stderr

## Лицензия

MIT

## Автор

Nercepot
