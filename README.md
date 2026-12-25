# NDI Broadcast Panel

Профессиональная панель управления NDI-источниками в стиле видеосвитчера (ATEM, vMix, OBS).

## Возможности

- 🔍 **Автоматический поиск** NDI источников в сети
- 📺 **Dual Monitor** — Program (в эфире) + Preview (готово к переключению)
- 🎛️ **Broadcast дизайн** — профессиональный интерфейс видеосвитчера
- ⚡ **Параллельное видео** — оба монитора обновляются в реальном времени (30 fps)
- 🔄 **CUT/FADE** — мгновенное или плавное переключение сцен
- 📡 **Список источников** с выделением Program
- ⚙️ **Автоматическое переключение** LIVE/DEMO режимов

## Режимы работы

### LIVE режим

Работает с реальными NDI-источниками через `ndi-python` библиотеку.

**Требования:**
- [NDI Tools 6.x](https://ndi.video/tools/)
- `ndi-python==6.3.2.6`
- Pillow и numpy

**Поддерживаемые форматы кадров:**
- `FOURCC_VIDEO_TYPE_UYVY` — конвертация через numpy (UYVY → RGB)
- `FOURCC_VIDEO_TYPE_BGRA` — прямо в PIL RGBA
- `FOURCC_VIDEO_TYPE_RGBA` — прямо в PIL RGBA
- `FOURCC_VIDEO_TYPE_RGBX` / `BGRX` — конвертация в RGBA

### DEMO режим

Автоматически активируется если NDI Runtime не установлен или источников не найдено. Генерирует тестовые видеопотоки для демонстрации интерфейса.

## Установка

### 1. Установка NDI Tools

Скачайте и установите [NDI Tools](https://ndi.video/tools/) с официального сайта.

### 2. Установка Python зависимостей

```bash
cd D:\python\ndi_remote
.venv\Scripts\python.exe -m pip install ndi-python Pillow numpy
```

### 3. Запуск

```powershell
cd D:\python\ndi_remote
.venv\Scripts\python.exe main.py
```

## Интерфейс Broadcast Panel

```
┌─────────────────────────────────────────────────────┐
│  🎛️ NDI Broadcast Panel         ● LIVE             │ ← Toolbar
├──────────────────────┬──────────────────────────────┤
│                      │                              │
│   PROGRAM            │   PREVIEW                    │
│   [🔴]               │   [🟠]                       │
│   (в эфире)          │   (готово к переключению)    │
│                      │                              │
├──────────────────────┴──────────────────────────────┤
│        [CUT]                 [FADE]                 │ ← Кнопки
├─────────────────────────────────────────────────────┤
│  📡 NDI Источники                                   │
│  ● Source 1 (Program)       PVS                     │
│  ● Source 2                   PVS                   │
│  ● Source 3                   PVS                   │
├─────────────────────────────────────────────────────┤
│  LIVE | Sources: 3 | PGM: Source 1 | PVS: —         │ ← Status
└─────────────────────────────────────────────────────┘
```

### Элементы интерфейса

| Элемент | Описание |
|---------|----------|
| **Program (PGM)** | Красный индикатор — что транслируется/показывается |
| **Preview (PVS)** | Оранжевый индикатор — готово к переключению |
| **CUT** | Мгновенное переключение Preview → Program |
| **FADE** | Плавное переключение (заглушка) |
| **PVS кнопка** | Добавляет источник в Preview |
| **Program highlight** | Источник выделен красным в списке |

### Управление

1. **Выбор источника** — клик по источнику в списке (добавляет в Preview и Program если пустой)
2. **Просмотр Preview** — клик по PVS кнопке у источника
3. **Переключение в эфир** — кнопка CUT (Preview → Program)
4. **Строка статуса** — показывает текущие PGM и PVS источники

## Структура проекта

```
ndi_remote/
├── main.py                  # Точка входа
├── app.py                   # Broadcast Panel приложение
├── config.py                # Настройки и темы
├── color_utils.py           # Конвертация UYVY → RGB
├── ndi_manager.py           # NDI менеджеры (LIVE/DEMO)
├── ui/
│   ├── broadcast_panel.py   # Broadcast Panel компоненты
│   └── widgets.py           # Виджеты
├── requirements.txt         # Зависимости
└── README.md                # Документация
```

## Зависимости

- Python 3.14+
- ndi-python 6.3.2.6 (опционально для LIVE режима)
- Pillow (для отображения кадров)
- numpy (для конвертации UYVY → RGB)
- tkinter (встроен в Python)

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

### Архитектура Broadcast Panel

1. **Finder Thread** — фоновый поиск NDI источников
2. **Receiver** — создаётся через `ndi.recv_create_v3(settings)`
3. **Recv Thread** — фоновый захват кадров (~30 fps)
4. **Frame Queue** — очередь кадров с maxsize=5
5. **Program Loop** — отдельный after() цикл для Program монитора
6. **Preview Loop** — отдельный after() цикл для Preview монитора
7. **Dual Monitor** — оба монитора обновляются параллельно
8. **CUT/FADE** — переключение сцен с управлением потоками

### Переключение сцен

```python
def on_source_selected(self, name, as_preview=False):
    # Останавливаем старые loop'ы
    self._stop_program_loop()
    self._stop_preview_loop()
    
    # Подписываемся на новый источник
    self.preview_source = name
    self.manager.subscribe(name)
    
    # Если Program пустой — показываем тот же источник
    if not self.program_source:
        self.program_source = name
        self.manager.subscribe(name)
    
    # Запускаем оба loop'а
    self._start_program_loop(name)
    self._start_preview_loop(name)

def on_cut(self):
    # Program = Preview
    self.program_source = self.preview_source
    
    # Старый Program → Preview
    if old_program:
        self.preview_source = old_program
    
    # Обновляем оба монитора
    self._start_program_loop(self.program_source)
    self._start_preview_loop(self.preview_source)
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
- NDI форматы: BGRA, RGBA, UYVY, RGBX, BGRX

## Лицензия

MIT

## Автор

Nercepot
