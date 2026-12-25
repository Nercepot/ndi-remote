"""
Конвертация UYVY в RGB напрямую через numpy.
NDI отдаёт UYVY: col0 чётные=U, col0 нечётные=V, col1=Y.
"""
import numpy as np


def uyvy_to_rgb(data, width, height):
    """
    Конвертирует UYVY numpy array в RGB.
    
    Формат данных (height, width, 2):
    - Col0 чётные столбцы: U (хрома)
    - Col0 нечётные столбцы: V (хрома)
    - Col1: Y (яркость)
    
    Возвращает: (height, width, 3) в RGB uint8
    """
    y = data[:, :, 1].astype(np.float64)
    u = data[:, ::2, 0].astype(np.float64)  # (h, w/2)
    v = data[:, 1::2, 0].astype(np.float64)  # (h, w/2)
    
    # Повторяем U и V для каждого пикселя в паре (4:2:2)
    u_full = np.repeat(u, 2, axis=1)
    v_full = np.repeat(v, 2, axis=1)
    
    # ITU-R BT.601 YUV→RGB
    r = np.clip(y + 1.402 * (v_full - 128), 0, 255).astype(np.uint8)
    g = np.clip(y - 0.344136 * (u_full - 128) - 0.714136 * (v_full - 128), 0, 255).astype(np.uint8)
    b = np.clip(y + 1.772 * (u_full - 128), 0, 255).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)


def uyvy_to_rgb_fast(data, width, height):
    """Быстрая версия."""
    return uyvy_to_rgb(data, width, height)