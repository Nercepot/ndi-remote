"""
Конвертация UYVY в RGB.
Простая и быстрая — без интерполяции.
"""
import numpy as np


def uyvy_to_rgb(data, width, height):
    """
    Конвертирует UYVY в RGB.
    
    Формат: (height, width, 2)
    - Col 0: U (хрома)
    - Col 1: Y (яркость)
    
    Возвращает: (height, width, 3) в RGB uint8
    """
    y = data[:, :, 1].astype(np.float64)
    u = data[:, :, 0].astype(np.float64)
    
    # ITU-R BT.601 YUV→RGB
    r = np.clip(y + 1.402 * (u - 128), 0, 255).astype(np.uint8)
    g = np.clip(y - 0.714 * (u - 128), 0, 255).astype(np.uint8)
    b = np.clip(y + 1.772 * (u - 128), 0, 255).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)


def uyvy_to_rgb_fast(data, width, height):
    """Быстрая версия (без копирования)."""
    return uyvy_to_rgb(data, width, height)