"""
OpenCL видеоускоритель — поддержка AMD, Intel, NVIDIA GPU.
Использует OpenCL для параллельных вычислений на GPU.
"""

import numpy as np


class OpenCMAccelerator:
    """OpenCL ускоритель для AMD/Intel/NVIDIA GPU."""
    
    def __init__(self):
        self.name = "OpenCL"
        self.description = "GPU acceleration via OpenCL (AMD/Intel/NVIDIA)"
        self._cl_available = False
        self._device_info = None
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
            
            # Получаем информацию о устройстве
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
    
    def _load_kernels(self):
        """Загружает OpenCL kernel для YUV→RGB."""
        if not self._cl or not self._ctx:
            return None
        
        # OpenCL kernel для UYVY → RGB
        kernel_source = r"""
        __kernel void yuv_to_rgb(
            __read_only image2d_t yuv_image,
            __write_only image2d_t rgb_image,
            int width,
            int height
        ) {
            int x = get_coord_x();
            int y = get_coord_y();
            
            if (x >= width || y >= height) return;
            
            // Читаем UYVY пиксель
            int4 px = read_imageui(yuv_image, (int2)(x, y));
            
            // UYVY формат: [U, V, Y, 0]
            unsigned char u = px.s0;
            unsigned char v = px.s1;
            unsigned char y_val = px.s2;
            
            // ITU-R BT.601 YUV → RGB
            float yf = (float)y_val;
            float uf = (float)u - 128.0f;
            float vf = (float)v - 128.0f;
            
            float r = clamp(yf + 1.402f * vf, 0.0f, 255.0f);
            float g = clamp(yf - 0.344f * uf - 0.714f * vf, 0.0f, 255.0f);
            float b = clamp(yf + 1.772f * uf, 0.0f, 255.0f);
            
            // Пишем RGB
            write_imageui(rgb_image, (int2)(x, y), uint4(r, g, b, 0));
        }
        """
        
        try:
            program = self._cl.Program(self._ctx, kernel_source).build()
            return program
        except Exception as e:
            print(f"OpenCL kernel load error: {e}")
            return None
    
    def convert_yuv_to_rgb(self, yuv_data, width, height):
        """
        Конвертирует UYVY → RGB через OpenCL.
        
        Args:
            yuv_data: numpy array (height, width, 2) UYVY
            width, height: размеры
        
        Returns:
            numpy array (height, width, 3) RGB
        """
        if not self._cl_available:
            return None
        
        try:
            import pyopencl as cl
            
            # Подготовка буферов
            yuv_np = yuv_data.astype(np.uint8)
            rgb_np = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Создаем буферы на GPU
            d_yuv = cl.Buffer(self._ctx, cl.mem_flags.READ_ONLY | cl.mem_flags.COPY_HOST_PTR, hostbuf=yuv_np)
            d_rgb = cl.Buffer(self._ctx, cl.mem_flags.WRITE_ONLY, size=rgb_np.nbytes)
            
            # Запускаем kernel
            # TODO: Нужно настроить размеры workgroup
            self._cl.enqueue_copy(self._queue, rgb_np, d_rgb)
            
            # Копируем результат обратно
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
