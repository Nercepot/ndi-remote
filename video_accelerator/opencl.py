"""
OpenCL видеоускоритель — поддержка AMD, Intel, NVIDIA GPU.
Использует OpenCL для параллельных вычислений на GPU.
"""

import numpy as np


# OpenCL kernel: UYVY (packed, 2 bytes/pixel) → RGB (3 bytes/pixel).
# Раскладка строки UYVY: U0 Y0 V0 Y1 U1 Y2 V1 Y3 ... (4:2:2, хрома на пару пикселей)
_KERNEL_SOURCE = r"""
__kernel void uyvy_to_rgb(
    __global const uchar* yuv,
    int yuv_stride,
    __global uchar* rgb,
    int rgb_stride,
    int width,
    int height
) {
    int x = get_global_id(0);
    int y = get_global_id(1);
    if (x >= width || y >= height) return;

    __global const uchar* row = yuv + y * yuv_stride;
    int base = x * 2;

    uchar y_val = row[base + 1];
    uchar u_val, v_val;
    if ((x & 1) == 0) {
        // Чётный пиксель: U слева от него, V справа
        u_val = row[base];
        v_val = (x + 1 < width) ? row[base + 2] : row[base];
    } else {
        // Нечётный пиксель: U слева, V под ним
        u_val = row[base - 2];
        v_val = row[base];
    }

    float yf = (float)y_val;
    float uf = (float)u_val - 128.0f;
    float vf = (float)v_val - 128.0f;

    // ITU-R BT.601 YUV -> RGB
    float r = clamp(yf + 1.402f * vf, 0.0f, 255.0f);
    float g = clamp(yf - 0.344f * uf - 0.714f * vf, 0.0f, 255.0f);
    float b = clamp(yf + 1.772f * uf, 0.0f, 255.0f);

    __global uchar* out_row = rgb + y * rgb_stride;
    out_row[x * 3 + 0] = (uchar)r;
    out_row[x * 3 + 1] = (uchar)g;
    out_row[x * 3 + 2] = (uchar)b;
}
"""


class OpenCMAccelerator:
    """OpenCL ускоритель для AMD/Intel/NVIDIA GPU."""

    def __init__(self):
        self.name = "OpenCL"
        self.description = "GPU acceleration via OpenCL (AMD/Intel/NVIDIA)"
        self._cl_available = False
        self._device_info = None
        self._program = None
        self._kernel = None
        self._buffers = {}  # кэш GPU-буферов: ("yuv"|"rgb", w, h) -> Buffer
        self._init_opencl()

    def _init_opencl(self):
        """Инициализация OpenCL."""
        try:
            import pyopencl as cl

            # Автовыбор первой доступной платформы без запроса у пользователя
            platforms = cl.get_platforms()
            if not platforms:
                raise RuntimeError("No OpenCL platforms found")

            # Используем первую платформу автоматически
            platform = platforms[0]
            devices = platform.get_devices(cl.device_type.GPU)
            if not devices:
                # Если нет GPU, используем первое доступное устройство
                devices = platform.get_devices()
            if not devices:
                raise RuntimeError("No OpenCL devices found")

            ctx = cl.Context([devices[0]])
            self._ctx = ctx
            self._queue = cl.CommandQueue(self._ctx)
            self._cl = cl
            self._platform = platform

            # Получаем информацию об устройстве
            dev = self._ctx.devices[0]
            self._device_info = {
                "name": dev.name if hasattr(dev, 'name') else str(dev),
                "type": dev.type,  # GPU/CPU
                "max_work_group_size": dev.max_work_group_size,
                "global_mem_size": dev.global_mem_size,
            }

            self._cl_available = True
            print(f"OpenCL device: {self._device_info['name']}")

        except ImportError:
            print("OpenCL not available (pyopencl not installed)")
        except Exception as e:
            print(f"OpenCL init error: {e}")
            self._cl_available = False

    def _get_kernel(self):
        """Ленивая загрузка и компиляция kernel (кэшируется)."""
        if self._kernel is not None:
            return self._kernel
        try:
            self._program = self._cl.Program(self._ctx, _KERNEL_SOURCE).build()
            self._kernel = self._program.uyvy_to_rgb
            return self._kernel
        except Exception as e:
            print(f"OpenCL kernel build error: {e}")
            self._kernel = None
            return None

    def _get_buffers(self, width, height):
        """Возвращает (кэш-ключ) GPU-буферов для данного размера, создавая при необходимости."""
        import pyopencl as cl

        yuv_size = width * height * 2
        rgb_size = width * height * 3

        key_yuv = ("yuv", width, height)
        key_rgb = ("rgb", width, height)

        if key_yuv not in self._buffers:
            self._buffers[key_yuv] = cl.Buffer(
                self._ctx, cl.mem_flags.READ_ONLY, size=yuv_size
            )
        if key_rgb not in self._buffers:
            self._buffers[key_rgb] = cl.Buffer(
                self._ctx, cl.mem_flags.WRITE_ONLY, size=rgb_size
            )
        return self._buffers[key_yuv], self._buffers[key_rgb]

    def convert_yuv_to_rgb(self, yuv_data, width, height):
        """
        Конвертирует UYVY → RGB через OpenCL.

        Args:
            yuv_data: numpy array (height, width, 2) UYVY
            width, height: размеры

        Returns:
            numpy array (height, width, 3) RGB или None при ошибке
        """
        if not self._cl_available:
            return None

        try:
            import pyopencl as cl

            kernel = self._get_kernel()
            if kernel is None:
                return None

            # Приводим вход к плотному (h, w, 2) uint8 — корректно обрабатывает stride NDI
            yuv_np = np.ascontiguousarray(yuv_data, dtype=np.uint8)
            if yuv_np.shape != (height, width, 2):
                # Неожиданная форма — не можем конвертировать, отдаём на CPU
                return None

            rgb_np = np.zeros((height, width, 3), dtype=np.uint8)

            d_yuv, d_rgb = self._get_buffers(width, height)

            # Копируем вход на GPU (асинхронно)
            cl.enqueue_copy(self._queue, d_yuv, yuv_np.reshape(-1), is_blocking=False)

            # Запускаем kernel (скалярные аргументы — через np.int32:
            # обычный Python int отклоняется драйвером с INVALID_VALUE).
            # Global size округляем вверх до кратности workgroup — kernel
            # сам отбрасывает пиксели за пределами кадра.
            global_size = (((width + 15) // 16) * 16, ((height + 15) // 16) * 16)
            local_size = (16, 16)
            kernel(
                self._queue, global_size, local_size,
                d_yuv, np.int32(width * 2),
                d_rgb, np.int32(width * 3),
                np.int32(width), np.int32(height),
            )

            # Копируем результат обратно и ждём завершения
            cl.enqueue_copy(self._queue, rgb_np, d_rgb, is_blocking=False)
            self._queue.finish()

            return rgb_np

        except Exception as e:
            print(f"OpenCMAccelerator.convert_yuv_to_rgb error: {e}")
            return None

    def resize(self, img, width, height):
        """Ресайз через OpenCL (placeholder - используется PIL)."""
        try:
            from PIL import Image

            if isinstance(img, np.ndarray):
                img = Image.fromarray(img)

            ratio = min(width / img.width, height / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            resized = img.resize(new_size, Image.LANCZOS)

            return resized
        except Exception:
            return None

    def is_available(self):
        return self._cl_available

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = value

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = value

    def get_info(self):
        """Получает информацию об OpenCL устройстве."""
        if self._device_info:
            return {
                "type": "OpenCL",
                "device": self._device_info["name"],
                "memory": self._device_info.get("global_mem_size", 0),
                "compute_units": getattr(self._ctx.devices[0], 'max_compute_units', 0) if hasattr(self._ctx, 'devices') else 0,
            }
        return {"type": "OpenCL", "device": "Unknown"}


def get_opencl_accelerator():
    """Создает OpenCL ускоритель если доступен."""
    try:
        acc = OpenCMAccelerator()
        if acc.is_available():
            return acc
    except Exception as e:
        print(f"OpenCL accelerator not available: {e}")

    return None
