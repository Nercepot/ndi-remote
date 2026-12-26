"""
NDI Менеджер — работа с источниками NDI.
Поддерживает LIVE (ndi-python) и DEMO режимы.
Использует видеоускоритель для конвертации YUV→RGB.
"""

import threading
import time
import queue

from color_utils import uyvy_to_rgb, uyvy_to_rgb_fast

# Видеоускоритель
try:
    from video_accelerator import get_accelerator
    ACCELERATOR = get_accelerator()
except Exception as e:
    print(f"NDI Manager: Video accelerator init error ({e})")
    ACCELERATOR = None


# ============================================================
# DEMO менеджер (для демонстрации без NDI)
# ============================================================

class DemoSource:
    """Демо-источник NDI."""
    def __init__(self, name, group=""):
        self.name = name
        self.group = group
        self.source_name = name


class DemoNDIManager:
    """Менеджер NDI в демо-режиме (генерирует тестовые данные)."""

    def __init__(self):
        self.sources = {}
        self.running = True
        self._frame_queues = {}
        self._start_demo_sources()

    def _start_demo_sources(self):
        """Создаёт демо-источники."""
        demo_sources = [
            ("CAMERA-01", "Studio"),
            ("CAMERA-02", "Studio"),
            ("CAMERA-03", "Stage"),
            ("DESKTOP-01", "Share"),
            ("OBS-BROWSER", "Overlay"),
            ("MIC-MAIN", "Audio"),
        ]
        for name, group in demo_sources:
            self.sources[name] = {
                "name": name,
                "short_name": name,
                "group": group,
                "ndi_name": name,
                "url_address": "",
            }
            self._create_frame_queue(name)

    def _create_frame_queue(self, name):
        """Создаёт очередь кадров для источника."""
        if name not in self._frame_queues:
            q = queue.Queue(maxsize=5)
            self._frame_queues[name] = q
            t = threading.Thread(
                target=self._simulate_video,
                args=(name, q),
                daemon=True
            )
            t.start()

    def get_sources(self):
        """Возвращает словарь источников."""
        # Отладка: печатаем количество источников
        if not self.sources and self.running:
            print(f"RealNDIManager.get_sources() called, sources={len(self.sources)}, running={self.running}")
        return dict(self.sources)

    def subscribe(self, source_name):
        """Подписывается на источник."""
        self._create_frame_queue(source_name)

    def unsubscribe(self, source_name):
        """Отписывается от источника."""
        self._frame_queues.pop(source_name, None)

    def get_frame(self, source_name):
        """Возвращает последний кадр из очереди."""
        q = self._frame_queues.get(source_name)
        if not q:
            return None
        try:
            return q.get(block=False)
        except queue.Empty:
            return None

    def _simulate_video(self, source_name, q):
        """Генерирует демо-кадр (~30 FPS)."""
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            return

        while self.running:
            img = self._generate_demo_frame(source_name)
            try:
                q.put(img, block=False)
            except queue.Full:
                pass
            time.sleep(0.03)

    def _generate_demo_frame(self, name):
        """Создаёт цветной паттерн на основе имени источника."""
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            return None

        seed = sum(ord(c) for c in name)
        r = (seed * 7) % 256
        g = (seed * 13) % 256
        b = (seed * 19) % 256

        img = Image.new("RGB", (640, 360), (0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Градиент
        for y in range(360):
            rr = max(0, min(255, r - int(y * 0.5)))
            gg = max(0, min(255, g - int(y * 0.3)))
            bb = max(0, min(255, b + int(y * 0.2)))
            draw.line([(0, y), (640, y)], fill=(rr, gg, bb))

        # Текст
        short_name = name.split(".")[-1] if "." in name else name
        draw.rectangle([200, 140, 440, 220], fill=(15, 52, 96))
        draw.text((220, 170), f"📹 {short_name}", fill=(0, 210, 255))
        draw.text((240, 200), "DEMO MODE", fill=(233, 69, 96))

        return img


# ============================================================
# LIVE менеджер (через ndi-python)
# ============================================================

class RealNDIManager:
    """Менеджер NDI через ndi-python библиотеку."""

    def __init__(self):
        self.ndi_instance = None
        self.finders = {}
        self.receivers = {}
        self.sources = {}  # Для UI (dict)
        self._source_objects = {}  # Для NDI (Source объекты)
        self.lock = threading.Lock()
        self.running = False
        self._recv_threads = {}
        self._frame_queues = {}
        self._last_frames = {}  # Кэш последнего кадра

    def initialize(self):
        """Инициализирует NDI. Идемпотентно: повторный вызов игнорируется."""
        if self.running:
            return
        try:
            import NDIlib as ndi
            ndi.initialize()
            self.ndi_instance = ndi.find_create_v2()
            self.running = True
            self._start_finder()
        except Exception as e:
            print(f"LIVE ERROR: {e}")
            raise

    def _start_finder(self):
        """Запускает поток поиска источников."""
        import NDIlib as ndi
        if not self.ndi_instance:
            self.ndi_instance = ndi.find_create_v2()
        self.finders["main"] = self.ndi_instance
        self._finder_thread = NDIFinderThread(self.ndi_instance, self)
        self._finder_thread.start()

    def shutdown(self):
        self.running = False
        time.sleep(0.5)

        for name in list(self.receivers.keys()):
            try:
                import NDIlib as ndi
                ndi.recv_destroy(self.receivers[name])
            except Exception:
                pass
            thr = self._recv_threads.get(name)
            if thr:
                thr.running = False
                try:
                    thr.join(timeout=2)
                except Exception:
                    pass

        if self.ndi_instance:
            try:
                import NDIlib as ndi
                ndi.find_destroy(self.ndi_instance)
            except Exception:
                pass

        self.receivers.clear()
        self.finders.clear()
        self.sources.clear()
        self._source_objects.clear()
        self._recv_threads.clear()
        self._frame_queues.clear()

    def get_sources(self):
        """Возвращает словарь источников."""
        with self.lock:
            return dict(self.sources)

    def subscribe(self, source_name):
        """Подписывается на источник для получения кадров."""
        if source_name in self.receivers:
            return self.receivers[source_name]

        with self.lock:
            # Используем Source объект из _source_objects, а не dict
            source = self._source_objects.get(source_name)

        if not source:
            return None

        try:
            import NDIlib as ndi
            # RecvCreateV3 — это settings обёртка, recv_create_v3() создаёт receiver capsule
            settings = ndi.RecvCreateV3(source)
            recv = ndi.recv_create_v3(settings)
            if not recv:
                raise RuntimeError("recv_create_v3 returned None")
            self.receivers[source_name] = recv

            q = queue.Queue(maxsize=5)
            self._frame_queues[source_name] = q

            recv_thread = NDIRecvThread(recv, source_name, q, self)
            recv_thread.start()
            self._recv_threads[source_name] = recv_thread

            return recv
        except Exception as e:
            print(f"Ошибка подписки на {source_name}: {e}")
            return None

    def unsubscribe(self, source_name):
        """Отписывается от источника."""
        if source_name not in self.receivers:
            return

        try:
            if source_name in self._recv_threads:
                self._recv_threads[source_name].running = False
                self._recv_threads[source_name].join(timeout=2)
        except Exception:
            pass

        try:
            import NDIlib as ndi
            ndi.recv_destroy(self.receivers[source_name])
        except Exception:
            pass

        del self.receivers[source_name]

        if source_name in self._frame_queues:
            q = self._frame_queues[source_name]
            while True:
                try:
                    q.get_nowait()
                except queue.Empty:
                    break
            del self._frame_queues[source_name]

        self._recv_threads.pop(source_name, None)

    def get_frame(self, source_name, timeout=0.01):
        """
        Возвращает последний кадр источника.

        Приоритет — кэш _last_frames (обновляется потоком приёма на каждом
        кадре). Это исключает гонку за очередь между Program/Preview loop'ами,
        которые читают один и тот же источник одновременно.
        """
        cached = self._last_frames.get(source_name)
        if cached is not None:
            return cached
        q = self._frame_queues.get(source_name)
        if q:
            try:
                return q.get(block=False)
            except queue.Empty:
                pass
        return None

    def update_source_info(self, source_info):
        """Обновляет информацию об источнике."""
        with self.lock:
            name = source_info.ndi_name if hasattr(source_info, 'ndi_name') else source_info.p_name
            # Сохраняем Source объект для NDI
            self._source_objects[name] = source_info
            # Сохраняем dict для UI
            self.sources[name] = {
                "name": name,
                "ndi_name": source_info.ndi_name if hasattr(source_info, 'ndi_name') else source_info.p_name,
                "short_name": (
                    source_info.ndi_name.split('(')[-1].rstrip(')')
                    if hasattr(source_info, 'ndi_name') and '(' in source_info.ndi_name
                    else name
                ),
                "group": "",
                "url_address": source_info.url_address if hasattr(source_info, 'url_address') else "",
            }


class NDIFinderThread(threading.Thread):
    """Фоновый поток поиска NDI источников."""

    def __init__(self, find_instance, manager):
        super().__init__(daemon=True)
        self.find_instance = find_instance
        self.manager = manager
        self.running = True
        self.sources = {}

    def run(self):
        while self.running:
            try:
                import NDIlib as ndi
                result = ndi.find_wait_for_sources(self.find_instance, 250)
                
                # Отладка: печатаем результат
                if not self.running:
                    break
                if result:
                    sources = ndi.find_get_current_sources(self.find_instance)
                    if sources and len(sources) > 0:
                        for src in sources:
                            name = src.ndi_name
                            if self.sources.get(name) is not src:
                                print(f"NDIFinder: Found source: {name}")
                                self.sources[name] = src
                                self.manager.update_source_info(src)
            except Exception as e:
                print(f"NDIFinder ERROR: {e}")
                import traceback
                traceback.print_exc()
            if not self.running:
                break
            time.sleep(0.5)


class NDIRecvThread(threading.Thread):
    """Фоновый поток приёма NDI кадров."""

    def __init__(self, recv, source_name, frame_queue, manager):
        super().__init__(daemon=True)
        self.recv = recv
        self.source_name = source_name
        self.frame_queue = frame_queue
        self.manager = manager
        self.running = True
        self.error = None
        self._error_shown = False
        self._count = 0  # Инициализируем счётчик

    def run(self):
        """Фоновый поток приёма NDI кадров."""
        print(f"NDIRecvThread[{self.source_name}] started")
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            print(f"NDIRecvThread[{self.source_name}] import error: {e}")
            self.running = False
            return

        while self.running:
            try:
                import NDIlib as ndi

                # Захватываем кадр непрерывно
                try:
                    frame_type, video_frame, audio_frame, meta_frame = \
                        ndi.recv_capture_v3(self.recv, 100, True, True, True)
                except Exception as e:
                    if not self._error_shown:
                        print(f"LIVE: Ошибка recv_capture_v3: {e}")
                        self._error_shown = True
                    time.sleep(0.1)
                    continue
                
                # Отладка: печатаем тип кадра
                if self._count % 30 == 0:  # Каждые 30 кадров
                    print(f"NDIRecv[{self.source_name}] type={frame_type}, video={'yes' if video_frame else 'no'}")

                self._count += 1

                # Обработка видео кадра
                if video_frame is not None and frame_type == ndi.FRAME_TYPE_VIDEO:
                    try:
                        width = int(video_frame.xres)
                        height = int(video_frame.yres)
                        fourcc = video_frame.FourCC

                        # video_frame.data — 3D numpy array (height, width, bytes_per_pixel),
                        # view на буфер NDI (действителен только до recv_free_video_v2).
                        # ascontiguousarray копирует данные с учётом line_stride_in_bytes.
                        arr = np.ascontiguousarray(video_frame.data)

                        img = None
                        if fourcc == ndi.FOURCC_VIDEO_TYPE_UYVY and arr.ndim == 3 and arr.shape[2] == 2:
                            # Конвертация UYVY→RGB через видеоускоритель (GPU),
                            # при неудаче — CPU fallback
                            rgb = None
                            if ACCELERATOR:
                                try:
                                    rgb = ACCELERATOR.convert_yuv_to_rgb(arr, width, height)
                                except Exception as acc_err:
                                    print(f"NDIRecvThread[{self.source_name}] accelerator error: {acc_err}")
                                    rgb = None
                            if rgb is None:
                                rgb = uyvy_to_rgb(arr, width, height)
                            if rgb is not None:
                                img = Image.fromarray(np.asarray(rgb), "RGB")
                        elif arr.ndim == 3 and arr.shape[2] == 4:
                            # BGRA/BGRX — каналы идут как B,G,R,X: меняем местами R и B
                            if fourcc in (ndi.FOURCC_VIDEO_TYPE_BGRA, ndi.FOURCC_VIDEO_TYPE_BGRX):
                                arr = arr[:, :, [2, 1, 0, 3]]
                            img = Image.fromarray(arr, "RGBA")
                        elif arr.ndim == 3 and arr.shape[2] == 2:
                            # Неизвестный 2-байтный формат — считаем UYVY
                            rgb = uyvy_to_rgb(arr, width, height)
                            if rgb is not None:
                                img = Image.fromarray(np.asarray(rgb), "RGB")

                        if img is None:
                            raise ValueError(f"Unsupported frame format: fourcc={fourcc} shape={arr.shape}")

                        try:
                            self.frame_queue.put(img, block=False)
                        except queue.Full:
                            pass
                        
                        # Кэшируем последний кадр
                        self.manager._last_frames[self.source_name] = img

                    except Exception as e2:
                        print(f"NDIRecvThread[{self.source_name}] Frame error: {e2}")

                # Освобождаем видео кадр
                if video_frame is not None:
                    try:
                        ndi.recv_free_video_v2(self.recv, video_frame)
                    except Exception:
                        pass

                # Освобождаем аудио кадр (иначе утечка памяти NDI)
                if audio_frame is not None:
                    try:
                        ndi.recv_free_audio_v3(self.recv, audio_frame)
                    except Exception:
                        pass

            except Exception as e:
                print(f"NDIRecvThread[{self.source_name}] error: {e}")
                import traceback
                traceback.print_exc()
                if not self.running:
                    break
                time.sleep(0.1)

        print(f"NDIRecvThread[{self.source_name}] stopped")
