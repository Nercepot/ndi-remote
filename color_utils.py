"""
Оптимизированная конвертация UYVY в RGB.
Правильно извлекает U и V из чередующихся столбцов.
"""
import numpy as np


def uyvy_to_rgb(data, width, height):
    """
    Конвертирует UYVY numpy array в RGB.
    
    UYVY формат: каждый пиксель = 2 байта [U/V, Y]
    - Чётные столбцы col0: U (хрома)
    - Нечётные столбцы col0: V (хрома)
    - Col1: Y (яркость)
    
    Args:
        data: numpy array формы (height, width, 2)
        width: ширина изображения
        height: высота изображения
    
    Returns:
        numpy array формы (height, width, 3) в RGB
    """
    # Извлекаем Y
    y = data[:, :, 1].astype(np.float64)
    
    # Извлекаем U и V из col0
    col = data[:, :, 0].astype(np.float64)
    
    # Чётные столбцы = U, нечётные = V
    u_ch = np.zeros((height, width), dtype=np.float64)
    v_ch = np.zeros((height, width), dtype=np.float64)
    u_ch[:, ::2] = col[:, ::2]   # Чётные = U
    v_ch[:, 1::2] = col[:, 1::2]  # Нечётные = V
    
    # Интерполяция соседних пикселей для плавности цвета
    u_ch = (np.roll(u_ch, -1, axis=1) + u_ch + np.roll(u_ch, 1, axis=1)) / 3.0
    v_ch = (np.roll(v_ch, -1, axis=1) + v_ch + np.roll(v_ch, 1, axis=1)) / 3.0
    
    # YUV to RGB конвертация
    r = np.clip(y + 1.402 * (v_ch - 128), 0, 255).astype(np.uint8)
    g = np.clip(y - 0.344136 * (u_ch - 128) - 0.714136 * (v_ch - 128), 0, 255).astype(np.uint8)
    b = np.clip(y + 1.772 * (u_ch - 128), 0, 255).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)


def uyvy_to_rgb_fast(data, width, height):
    """
    Быстрая UYVY to RGB конвертация без интерполяции.
    """
    y = data[:, :, 1].astype(np.float64)
    col = data[:, :, 0].astype(np.float64)
    
    # Упрощённая версия (менее точная, но быстрая)
    r = np.clip(y + 1.402 * (col - 128), 0, 255).astype(np.uint8)
    g = np.clip(y - 0.532 * (col - 128), 0, 255).astype(np.uint8)
    b = np.clip(y + 1.772 * (col - 128), 0, 255).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)