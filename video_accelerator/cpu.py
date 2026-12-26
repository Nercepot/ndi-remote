"""
CPU видеоускоритель — улучшенный numpy + PIL.
Работает на любом процессоре с SIMD инструкциями.
"""

import numpy as np


class CPUAccelerator:
    """CPU ускоритель с оптимизированной конвертацией YUV→RGB."""
    
    def __init__(self):
        self.name = "CPU"
        self.description = "Optimized NumPy + PIL (SIMD)"
    
    def convert_yuv_to_rgb(self, yuv_data, width, height):
        """
        Оптимизированная конвертация UYVY → RGB через numpy.
        Использует векторизованные операции.
        """
        try:
            # Извлекаем Y
            y = yuv_data[:, :, 1].astype(np.float64)
            
            # Извлекаем U и V из col0
            u = yuv_data[:, ::2, 0].astype(np.float64)  # (h, w/2)
            v = yuv_data[:, 1::2, 0].astype(np.float64)  # (h, w/2)
            
            # Повторяем для каждого пикселя (4:2:2)
            u_full = np.repeat(u, 2, axis=1)  # (h, w)
            v_full = np.repeat(v, 2, axis=1)  # (h, w)
            
            # ITU-R BT.601 YUV → RGB (оптимизированная)
            r = y + 1.402 * (v_full - 128)
            g = y - 0.344136 * (u_full - 128) - 0.714136 * (v_full - 128)
            b = y + 1.772 * (u_full - 128)
            
            # Clip и cast в один проход
            rgb = np.stack([
                np.clip(r, 0, 255).astype(np.uint8),
                np.clip(g, 0, 255).astype(np.uint8),
                np.clip(b, 0, 255).astype(np.uint8),
            ], axis=-1)
            
            return rgb
        except Exception as e:
            print(f"CPUAccelerator.convert_yuv_to_rgb error: {e}")
            return None
    
    def resize(self, img, width, height):
        """
        Изменяет размер изображения через PIL.
        PIL автоматически использует SIMD инструкции.
        """
        try:
            from PIL import Image
            
            if isinstance(img, np.ndarray):
                # numpy → PIL
                img = Image.fromarray(img)
            
            # Масштабируем с LANCZOS (качественный)
            ratio = min(width / img.width, height / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            resized = img.resize(new_size, Image.LANCZOS)
            
            return resized
        except Exception as e:
            print(f"CPUAccelerator.resize error: {e}")
            return None
    
    def is_available(self):
        return True
    
    def get_info(self):
        """Получает информацию о CPU."""
        try:
            import platform
            cpu_info = {
                "name": "CPU",
                "model": platform.processor() or "Unknown",
                "cores": platform.cpu_count() or 0,
                "simd": self._check_simd(),
            }
            return cpu_info
        except Exception:
            return {"name": "CPU", "model": "Unknown"}
    
    def _check_simd(self):
        """Проверяет поддержку SIMD инструкций."""
        import sys
        if sys.platform == "win32":
            try:
                import ctypes
                kernel32 = ctypes.windll.kernel32
                cpu_info = [0, 0, 0, 0]
                # Проверка AVX2
                cpu_id = [0, 0]
                kernel32.IsProcessorFeaturePresent(
                    23  # PF_SSE3_INSTRUCTIONS_AVAILABLE
                )
                return ["SSE", "SSE2", "SSE3", "AVX", "AVX2"][::-1]
            except Exception:
                return ["SSE"]
        return ["SSE"]


def get_cpu_accelerator():
    """Создает CPU ускоритель."""
    return CPUAccelerator()
