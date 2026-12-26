# NDI Broadcast Panel (vMix Style)

Профессиональная панель управления NDI-источниками в стиле видеосвитчера vMix.

## Возможности

- 🔍 **Автоматический поиск** NDI источников в сети
- 📺 **Dual Monitor** — Program (красный) + Preview (оранжевый) в реальном времени
- 🖥️ **vMix дизайн** — профессиональный тёмный интерфейс видеосвитчера
- ⚡ **Видеоускорение** — GPU acceleration (NVIDIA CUDA + AMD/Intel OpenCL)
- 🎯 **PGM/PVS кнопки** — выбор сцены для каждого источника
- 🔄 **CUT/FADE** — мгновенное или плавное переключение
- 📡 **Горизонтальная сетка** — источники с мини-превью в реальном времени
- 🎬 **Первый источник в Preview** — автоматически при запуске
- ⚙️ **Автоматическое переключение** LIVE/DEMO режимов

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

```bash
# NVIDIA GPU (рекомендуется для NVIDIA)
pip install pycuda

# AMD/Intel GPU
pip install pyopencl

# Или оба для максимальной совместимости
pip install pycuda pyopencl
```

### 4. Запуск

```powershell
cd D:\python\ndi_remote
.venv\Scripts\python.exe main.py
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

## FIFINE D6 Stream Deck Integration

Управление панелью через кнопки и энкодеры Fifine D6 (HotSpot StreamDeck).

### Возможности

- 🎛️ **6 кнопок** — CUT, FADE, PGM, PVS, PREV, NEXT
- 🎚️ **Энкодеры** — переключение источников (PREV/NEXT)
- ⚡ **TCP сервер** — коммуникация через localhost:18672
- 🔌 **Plugin** — HotSpot StreamDeck совместимый плагин

### Установка плагина

1. **Скопируйте плагин** в папку StreamDeck:
```
D:\python\ndi_remote\plugins\com.ndi.remote.sdPlugin
  → C:\Users\admin\AppData\Roaming\HotSpot\StreamDock\plugins\com.ndi.remote.sdPlugin
```

2. **Откройте HotSpot StreamDeck**:
   - Перейдите в "Plugins" → "NDI"
   - Найдите "NDI Remote"
   - Нажмите "Install"

3. **Добавьте кнопки на панель**:
   - CUT — Мгновенное переключение
   - FADE — Плавное переключение
   - PGM — Добавить в Program
   - PVS — Добавить в Preview
   - PREV/NEXT — Переключение источников (Knob)

### Карта кнопок

**По умолчанию (config_d6.json):**

| Ряд 1 | R1C1 | R1C2 | R1C3 | R1C4 | R1C5 |
|-------|------|------|------|------|------|
| **Действие** | PGM 1 | PGM 2 | PGM 3 | PGM 4 | CUT |
| **Источник** | #0 | #1 | #2 | #3 | - |

| Ряд 2 | R2C1 | R2C2 | R2C3 | R2C4 | R2C5 |
|-------|------|------|------|------|------|
| **Действие** | PVS 1 | PVS 2 | PVS 3 | PVS 4 | FADE |
| **Источник** | #0 | #1 | #2 | #3 | - |

| Энкодеры | Левый | Правый |
|----------|-------|--------|
| **Действие** | PREV | NEXT |

**Редактирование через GUI:**
```bash
# Запустите редактор
D:\python\ndi_remote\edit_d6_config.bat
```

**Возможности редактора:**
- ✏️ Редактировать действие, метку, индекс источника
- ➕ Добавлять новые кнопки
- 🗑️ Удалять кнопки
- 💾 Сохранять/загружать конфигурацию
- 🔄 Сбросить на значения по умолчанию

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
├── main.py                  # Точка входа
├── app.py                   # vMix Panel приложение
├── config.py                # Настройки и темы
├── config_d6.json           # FIFINE D6 кнопка конфигурация
├── d6_config_editor.py      # GUI редактор конфигурации
├── edit_d6_config.bat       # Лаунчер редактора
├── color_utils.py           # Конвертация UYVY → RGB
├── ndi_manager.py           # NDI менеджеры (LIVE/DEMO)
├── fifine_controller.py     # FIFINE D6 контроллер
├── video_accelerator/       # Видеоускоритель
│   ├── __init__.py          # Фабрика ускорителей
│   ├── base.py              # Базовый интерфейс
│   ├── cpu.py               # CPU (NumPy + PIL)
│   ├── cuda.py              # NVIDIA CUDA
│   ├── opencl.py            # AMD/Intel/NVIDIA OpenCL
│   └── detect.py            # Детект железа
├── plugins/
│   └── com.ndi.remote.sdPlugin/  # Stream Deck плагин
│       ├── manifest.json    # Описание плагина
│       ├── NDIRemoteController.py  # Контроллер
│       ├── index_pi.html    # PropertyInspector
│       └── static/images/   # Иконки
├── ui/
│   ├── v_mix_panel.py       # vMix Panel компоненты
│   └── widgets.py           # Виджеты
├── requirements.txt         # Зависимости
└── README.md                # Документация
```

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
| AMD | OpenCL | `pyopencl` | `pip install pyopencl` |
| Intel | OpenCL | `pyopencl` | `pip install pyopencl` |

### Приоритет ускорителей

```
1. CUDA (NVIDIA) — максимальная производительность
2. OpenCL (AMD/Intel/NVIDIA) — универсальное ускорение
3. CPU (NumPy + PIL) — fallback для любого CPU
```

### Автоматический выбор

```bash
# Автовыбор (по умолчанию)
python main.py

# Принудительный CPU
NDI_ACCELERATOR=cpu python main.py

# Принудительный CUDA
NDI_ACCELERATOR=cuda python main.py

# Принудительный OpenCL
NDI_ACCELERATOR=opencl python main.py
```

### Консольный вывод

```
=== Hardware Detection ===
OpenCL GPUs: 1 found
  - AMD: Radeon RX 580
GPU: No
CPU: 8 cores
==========================

VideoAccelerator: Using OpenCL (GPU acceleration via OpenCL)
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
3. **Recv Thread** — фоновый захват кадров (~30 fps)
4. **Frame Queue** — очередь кадров с maxsize=5
5. **Program Loop** — отдельный after() цикл для Program монитора
6. **Preview Loop** — отдельный after() цикл для Preview монитора
7. **Dual Monitor** — оба монитора обновляются параллельно
8. **PGM/PVS Buttons** — выбор сцены для каждого источника
9. **CUT/FADE** — переключение сцен с управлением потоками
10. **Video Accelerator** — GPU/CPU ускорение конвертации
11. **TCP Server** — порт 18672 для Stream Deck плагина
12. **FIFINE D6 Controller** — USB/HID контроллер (Stream Deck plugin)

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

## Лицензия

MIT

## Автор

Nercepot
