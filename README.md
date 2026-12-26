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
| `GET /sources` | NDI-источники + текущие PGM/PVS + ряды `pgm_row`/`pvs_row` (по 5 слотов) |
| `GET /config` | Назначение источников по рядам PGM/PVS (файл `config_sources.json`) |
| `POST /action` | Действие кнопки: `cut`, `fade`, `pgm`, `pvs`, `prev`, `next`, `volume`; для `pgm`/`pvs` — `slot` (1–5) или `source` |

Пример проверки:

```powershell
Invoke-WebRequest http://127.0.0.1:18680/health -UseBasicParsing
curl http://127.0.0.1:18680/metrics
```

## Интерфейс vMix

ATEM-раскладка: два монитора рядом (PGM/PVS), под ними — **два ряда
источников**: ряд 1 (сверху, красный) → PROGRAM, ряд 2 (снизу, оранжевый)
→ PREVIEW. **Каждый ряд показывает все найденные источники** с живым
превью. CUT/FADE — под мониторами.

```
┌──────────────────────────────────────────────────────────────┐
│  🎛️ NDI Broadcast Panel (vMix)          ● LIVE  ⚙          │ ← Toolbar
├───────────────────────────────┬──────────────────────────────┤
│                               │                              │
│   PROGRAM [🔴]                │   PREVIEW [🟠]               │
│   (в эфире)                   │   (готово к переключению)    │
│                               │                              │
├───────────────────────────────┴──────────────────────────────┤
│  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐   ← ряд PGM → PROGRAM    │
│  │прев│ │прев│ │прев│ │прев│ │прев│     (клик = в эфир)       │
│  └────┘ └────┘ └────┘ └────┘ └────┘                          │
│  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐   ← ряд PVS → PREVIEW    │
│  │прев│ │прев│ │прев│ │прев│ │прев│     (клик = в превью)     │
│  └────┘ └────┘ └────┘ └────┘ └────┘                          │
├──────────────────────────────────────────────────────────────┤
│                     [ CUT ]      [ FADE ]                    │
└──────────────────────────────────────────────────────────────┘
```

### Элементы интерфейса

| Элемент | Описание |
|---------|----------|
| **Program (PGM)** | Красный индикатор — что транслируется |
| **Preview (PVS)** | Оранжевый индикатор — готово к переключению |
| **Ряд PGM (ряд 1, сверху)** | Tiles **всех** источников; клик — источник идёт в эфир |
| **Ряд PVS (ряд 2, снизу)** | Tiles **всех** источников; клик — источник в превью |
| **Mini-превью** | Живое видео источника в каждой плитке (приложение подписано на все источники) |
| **CUT / FADE** | Мгновенное / плавное переключение PVS → PGM |
| **⚙ (тулбар)** | Диалог настройки рядов: сетка 2×5 (какой источник закреплён в каком слоте) |

### Резервные слоты (5 на ряд)

Каждый ряд (`pgm_row` / `pvs_row`) — фиксированный массив из **5 слотов**
в `config_sources.json` (`null` — слот пуст):

```json
{
  "pgm_row": ["Source A", null, "Source C", null, null],
  "pvs_row": ["Source B", null, null, null, null]
}
```

Слоты видны плагину D6: кнопка PGM/PVS может отправлять `{"slot": N}` —
приложение возьмёт источник из N-го слота ряда. Явный `source` в payload
перекрывает слот (используется Property Inspector).

### Управление

| Действие | Результат |
|----------|-----------|
| Клик по плитке в ряду PGM (ряд 1) | Источник → PROGRAM |
| Клик по плитке в ряду PVS (ряд 2) | Источник → PREVIEW |
| CUT | Preview → Program, старый Program → Preview |
| FADE | Плавное (как CUT) |
| ⚙ | Назначить, какой источник занимает какой слот ряда (сетка 2×5) |

### Поведение при запуске

1. Ряды восстанавливаются из `config_sources.json`; если конфиг пуст —
   первый источник → PGM, второй → PVS
2. Оба монитора обновляются параллельно в реальном времени
3. Приложение **подписывается на все источники** — обе полосы показывают
   живые превью

# FIFINE D6 Control — Инструкция

## Как это работает

NDI Remote — нативный плагин для **fifine Control Deck** (StreamDock, SDK v2):

```
FIFINE D6 (кнопка) → fifine Control Deck → плагин com.ndi.remote.sdPlugin
                                                │  HTTP POST
                                                ▼
                                  NDI Remote (метрики/API на 18680)
```

Легаси TCP-контроллеры (`fifine_controller.py`, `fifine_mapper*.py`) **удалены** —
весь обмен идёт через HTTP API приложения.

## Actions плагина

| UUID действия | HTTP-запрос | Описание |
|---------------|-------------|----------|
| `com.ndi.remote.cut` | `{"action":"cut"}` | CUT — мгновенный переход PVS→PGM |
| `com.ndi.remote.fade` | `{"action":"fade"}` | FADE — плавный переход |
| `com.ndi.remote.pgm` | `{"action":"pgm","slot":N}` | Выбрать источник из N-го слота ряда **PROGRAM** (1–5) |
| `com.ndi.remote.pvs` | `{"action":"pvs","slot":N}` | Выбрать источник из N-го слота ряда **PREVIEW** (1–5) |
| `com.ndi.remote.prev` | `{"action":"prev"}` | Предыдущий источник |
| `com.ndi.remote.next` | `{"action":"next"}` | Следующий источник |

PGM/PVS — одно действие с полем `slot` (не десять отдельных UUID).
Если слот не задан или пуст, можно передать явный `{"action":"pgm","source":"..."}`;
если нет ни слота, ни источника — приложение берёт первый доступный.

Все действия отправляются на `http://127.0.0.1:18680/action`:

```bash
curl -X POST http://127.0.0.1:18680/action -H "Content-Type: application/json" -d "{\"action\":\"cut\"}"
curl -X POST http://127.0.0.1:18680/action -H "Content-Type: application/json" -d "{\"action\":\"pvs\",\"slot\":2}"
```

## Установка плагина

1. Скопируйте папку `plugins/com.ndi.remote.sdPlugin` в
   `%APPDATA%\HotSpot\StreamDock\plugins\`:

   ```powershell
   Copy-Item -Recurse D:\python\ndi_remote\plugins\com.ndi.remote.sdPlugin "$env:APPDATA\HotSpot\StreamDock\plugins\"
   ```

2. **Перезапустите fifine Control Deck** — папка плагинов сканируется только при запуске.
3. В приложении устройства D6 найдите действия «NDI Remote» (CUT, FADE, PGM, PVS, Prev, Next)
   и назначьте кнопки.

## Property Inspector (выбор источника)

Действия PGM/PVS открывают Property Inspector:

- **Выпадающий список слотов** (1–5) для каждого ряда PGM/PVS — выбор
  источника, закреплённого за слотом в `config_sources.json`
- **Сводная таблица слотов**: слот → имя источника (или «пусто»)
- **Ручной выбор источника** — список NDI-источников (`GET /sources`);
  сработает как override, когда слот не задан
- Кнопки «PGM» и «PVS» рядом с источником задают, в какой ряд
  (эфира/превью) попадёт выбор

## HTTP API приложения (порт 18680)

| Метод | Путь | Назначение |
|-------|------|------------|
| GET | `/health` | Состояние приложения |
| GET | `/metrics` | Метрики (FPS, задержки) |
| GET | `/issues` | Список проблем |
| GET | `/log?lines=100` | Хвост лога |
| GET | `/sources` | NDI-источники + `program`/`preview` + `slots` + ряды `pgm_row`/`pvs_row` (массивы по 5, `null` — пустой слот) |
| GET | `/config` | Настройка рядов (`config_sources.json`) |
| POST | `/action` | Действие кнопки: `cut`, `fade`, `pgm`, `pvs`, `prev`, `next`, `volume`; для `pgm`/`pvs` — `slot` (1–5) или `source` |

CORS разрешён (`*`) — плагин и Property Inspector работают из браузера Control Deck.

## Диагностика

- `GET /log?lines=50` — последние записи (включая `APP: plugin action ...` о нажатиях D6).
- Логи Control Deck: `%APPDATA%\HotSpot\StreamDock\logs\log-*.txt`.
- Проверка живости: `curl http://127.0.0.1:18680/health`.


## Структура проекта

```
ndi_remote/
├── main.py                  # Точка входа (глобальный перехватчик исключений)
├── app.py                   # vMix Panel приложение
├── config.py                # Настройки и темы
├── color_utils.py           # Конвертация UYVY → RGB
├── ndi_manager.py           # NDI менеджеры (LIVE/DEMO)
├── metrics.py               # HTTP-мониторинг и API (порт 18680)
├── agent_report.py          # Агрегированный отчёт
├── ai_operator.py           # AI-оператор сессии
├── shot_app_window.py       # Скриншот окна приложения (для отладки UI)
├── test_accelerator.py      # Тест видеоускорителя
├── run.bat                  # Быстрый запуск
├── video_accelerator/       # Видеоускоритель
│   ├── __init__.py          # Фабрика ускорителей
│   ├── base.py              # Базовый интерфейс
│   ├── cpu.py               # CPU (NumPy + PIL)
│   ├── cuda.py              # NVIDIA CUDA
│   ├── opencl.py            # AMD/Intel/NVIDIA OpenCL (UYVY→RGB ядро)
│   └── detect.py            # Детект железа
├── plugins/
│   └── com.ndi.remote.sdPlugin/  # Плагин fifine Control Deck (SDK v2)
│       ├── manifest.json    # Действия: cut, fade, pgm, pvs, prev, next
│       ├── index.html       # HTML-оболочка (хост внедряет SDK)
│       ├── plugin.js        # Логика: WebSocket + HTTP на 18680
│       ├── index_pi.html    # Property Inspector (выбор источника)
│       ├── index_pi.js      # Логика Property Inspector (/sources, /config)
│       └── static/images/   # Иконки
├── config_sources.json      # Ряды PGM/PVS: массивы по 5 слотов, null — пусто (локально, в .gitignore)
├── ui/
│   ├── v_mix_panel.py       # ATEM-компоненты: мониторы, два ряда источников с превью, тулбар
│   ├── source_settings.py   # Диалог настройки рядов (сетка 2×5: слот → источник)
│   ├── broadcast_panel.py   # Панель вещания
│   ├── obs_design.py        # OBS-стили
│   ├── panels.py            # Панели
│   └── widgets.py           # Виджеты
├── requirements.txt         # Зависимости
└── README.md                # Документация
```

> `fifine_controller.py`, `fifine_mapper*.py`, `fifine_bridge.py`, `config_d6.json`,
> `d6_config_editor.py`, `FIFINE_CONTROL.md` — легаси TCP-схемы управления D6.
> Не используются: актуальный путь — плагин SDK v2 + HTTP API на 18680.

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
11. **HTTP API** — порт 18680 (`metrics.py`): `/action` для кнопок плагина D6, `/sources`, `/config` для Property Inspector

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

### 27.12.2026 (вечер)
- **Изменено:** два ряда источников — ряд 1 (PGM → PROGRAM) сверху,
  ряд 2 (PVS → PREVIEW) снизу; **каждый ряд показывает все источники**
  с живым превью (приложение подписано на все источники);
  полоса «ДРУГИЕ» удалена как избыточная
- **Добавлено:** резервные слоты 1–5 на ряд (`config_sources.json`:
  фиксированные массивы `pgm_row`/`pvs_row`, `null` — пустой слот);
  действие плагина `pgm`/`pvs` принимает `{"slot": N}`
- **Изменено:** `GET /sources` возвращает `slots`, `pgm_row`, `pvs_row`;
  Property Inspector: выпадающие списки слотов + сводная таблица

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
