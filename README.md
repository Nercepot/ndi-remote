# NDI Virtual Remote Control Panel

Профессиональный пульт для управления NDI-источниками в стиле OBS Studio.

## Возможности

- 🔍 **Автоматический поиск** NDI источников в сети
- 📺 **Предпросмотр** видео-потоков в реальном времени (30 fps)
- 🎛️ **OBS Studio дизайн** — профессиональный интерфейс с тёмной темой
- 🔄 **Автоматическое переключение** LIVE/DEMO режимов
- ⚡ **Оптимизированная конвертация** UYVY → RGB через numpy
- 🖥️ **Плавное переключение** источников без зависаний

## Режимы работы

### LIVE режим

Работает с реальными NDI-источниками через `ndi-python` библиотеку.

**Требования:**
- NDI Runtime ([скачать])([[https://www.newtek.com/ndi/tools/](https://downloads.ndi.tv/Tools/NDI%206%20Tools.exe)])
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

### 1. Установка NDI Runtime

Скачайте и установите [NDI Runtime](https://www.newtek.com/ndi/tools/) с официального сайта.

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

## Интерфейс

### OBS Studio стиль
- **Верхняя панель** — название приложения и индикатор режима (LIVE/DEMO)
- **Левая панель** — список NDI источников с кнопками переключения
- **Правая панель** — видеомонитор с индикатором статуса
- **Нижняя строка** — статус приложения

### Управление
- Клик по источнику в списке — переключение на источник
- Кнопка ▶ — быстрый просмотр
- Индикатор статуса: 🔴 ошибка, 🟡 preview, 🟢 program

## Структура проекта

```
ndi_remote/
├── main.py              # Точка входа
├── app.py               # Главное приложение
├── config.py            # Настройки и темы
├── color_utils.py       # Конвертация UYVY → RGB
├── ndi_manager.py       # NDI менеджеры (LIVE/DEMO)
├── ui/
│   ├── obs_design.py    # OBS Studio дизайн
│   └── widgets.py       # Виджеты
├── requirements.txt     # Зависимости
└── README.md            # Документация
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

### Архитектура приложения

1. **Finder Thread** — фоновый поиск NDI источников
2. **Receiver** — создаётся через `ndi.recv_create_v3(settings)`
3. **Recv Thread** — фоновый захват кадров (~30 fps)
4. **Frame Queue** — очередь кадров с maxsize=5
5. **UI Update Loop** — обновление интерфейса каждый кадр
6. **Source Switching** — корректное переключение с остановкой старых потоков

### Управление источниками

```python
def on_source_selected(self, name):
    # Останавливаем старый frame loop
    self._stop_frame_loop()
    
    # Отписываемся от старого источника
    if self.current_source:
        self.manager.unsubscribe(self.current_source)
    
    # Подписываемся на новый
    self.manager.subscribe(name)
    self._start_frame_loop(name)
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
- NDI Runtime 6.x
- NDI форматы: BGRA, RGBA, UYVY, RGBX, BGRX

## Лицензия

MIT

## Автор

Nercepot
