# NDI Virtual Remote Control Panel

Виртуальный пульт для управления NDI-источниками в сети.

## Возможности

- 🔍 **Автоматический поиск** NDI источников в сети
- 📺 **Предпросмотр** видео-потоков в реальном времени
- 🔊 **Управление звуком** — mute/unmute, регулировка громкости
- 📋 **Список источников** с иконками статуса
- 🖥️ **Адаптивный интерфейс** с тёмной темой
- 🔄 **Автоматическое переключение** LIVE/DEMO режимов

## Режимы работы

### LIVE режим

Работает с реальными NDI-источниками через `ndi-python` библиотеку.

**Требования:**
- NDI Runtime (https://www.newtek.com/ndi/tools/)
- `ndi-python==6.3.2.6`
- Pillow (для отображения кадров)

**Поддерживаемые форматы кадров:**
- `FOURCC_VIDEO_TYPE_BGRA` — прямо в PIL RGBA
- `FOURCC_VIDEO_TYPE_RGBA` — прямо в PIL RGBA
- `FOURCC_VIDEO_TYPE_UYVY` — конвертация через numpy (UYVY → RGB)
- `FOURCC_VIDEO_TYPE_RGBX` — конвертация в RGBA
- `FOURCC_VIDEO_TYPE_BGRX` — конвертация в RGBA

### DEMO режим

Используется если NDI Runtime не установлен или источников не найдено.
Генерирует тестовые видеопотоки для демонстрации интерфейса.

**Автоматическое переключение:** Если NDI Runtime не найден или источники не обнаружены, приложение автоматически переключается в DEMO режим и показывает причину в консоли.

## Установка

### 1. Установка NDI Runtime

Скачайте и установите [NDI Runtime](https://www.newtek.com/ndi/tools/) с официального сайта.

### 2. Установка Python зависимостей

```bash
cd D:\python\ndi_remote
.venv\Scripts\python.exe -m pip install ndi-python Pillow
```

Или через pyproject.toml:
```bash
pip install -r requirements.txt
```

### 3. Запуск

```powershell
cd D:\python\ndi_remote
.venv\Scripts\python.exe main.py
```

Или через bat файл:
```bash
D:\python\ndi_remote\run.bat
```

## Структура проекта

```
ndi_remote/
├── main.py          # Точка входа
├── app.py           # Главное приложение
├── config.py        # Настройки и цвета
├── ndi_manager.py   # NDI менеджеры (LIVE/DEMO)
├── ui/
│   ├── widgets.py   # Виджеты источников
│   └── panels.py    # Панели (видео, управление)
├── requirements.txt # Зависимости
├── pyproject.toml   # Настройки проекта
└── README.md        # Документация
```

## Зависимости

- Python 3.14+
- ndi-python 6.3.2.6 (опционально для LIVE режима)
- Pillow (для предпросмотра)
- numpy (для конвертации UYVY → RGB)
- tkinter (встроен в Python)

## Горячие клавиши

| Клавиша | Действие |
|---------|----------|
| `Ctrl+R` | Обновить список источников |
| `M` | Mute/Unmute выбранного источника |
| `Space` | Выбрать/снять предпросмотр |

## Технические детали

### Конвертация UYVY в RGB

NDI источники транслируют видео в формате UYVY (4:2:2 chroma subsampling).
Для отображения в PIL используется numpy-конвертация:

```python
# Извлекаем Y и U/V каналы
y = data[:, :, 1].astype(np.float64)  # Яркость
c = data[:, :, 0].astype(np.float64)  # Хрома (U для чётных, V для нечётных столбцов)

# YUV → RGB конвертация
r = np.clip(y + 1.402 * (c - 128), 0, 255).astype(np.uint8)
g = np.clip(y - 0.714 * (c - 128), 0, 255).astype(np.uint8)
b = np.clip(y + 1.772 * (c - 128), 0, 255).astype(np.uint8)
```

### Архитектура захвата кадров

1. **Finder Thread** — фоновый поток поиска NDI источников через `ndi.find_wait_for_sources()`
2. **Receiver** — создаётся через `ndi.recv_create_v3(settings)`, возвращает C++ capsule
3. **Recv Thread** — фоновый поток захвата кадров через `ndi.recv_capture_v3()`
4. **Frame Queue** — очередь кадров для передачи в основной поток
5. **UI Update Loop** — периодическое получение кадров из очереди и обновление виджета

### Использование ndi-python

```python
import NDIlib as ndi

# Инициализация
ndi.initialize()
find = ndi.find_create_v2()

# Поиск источников
ndi.find_wait_for_sources(find, 250)
sources = ndi.find_get_current_sources(find)

# Создание приёмника
src = sources[0]  # Source объект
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
