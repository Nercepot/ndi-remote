"""
Оптимизированная конвертация UYVY в RGB.
Использует numpy для векторизованных операций.
"""
import numpy as np

def uyvy_to_rgb(data, width, height):
    """
    Конвертирует UYVY numpy array в RGB.
    
    UYVY формат: каждый пиксель = 2 байта [U/V, Y]
    Чётные столбцы: U (хрома)
    Нечётные столбцы: V (хрома)
    Все столбцы: Y (яркость)
    
    Args:
        data: numpy array формы (height, width, 2)
        width: ширина изображения
        height: высота изображения
    
    Returns:
        numpy array формы (height, width, 3) в RGB
    """
    # Извлекаем каналы
    y = data[:, :, 1].astype(np.float64)
    c = data[:, :, 0].astype(np.float64)
    
    # Правильная YUV to RGB конвертация
    # R = Y + 1.402 * (V - 128)
    # G = Y - 0.344136 * (U - 128) - 0.714136 * (V - 128)
    # B = Y + 1.772 * (U - 128)
    
    # Для UYVY: чётные столбцы содержат U, нечётные содержат V
    u_ch = np.zeros((height, width), dtype=np.float64)
    v_ch = np.zeros((height, width), dtype=np.float64)
    
    # Заполняем U и V
    u_ch[:, ::2] = c[:, ::2]  # Чётные = U
    v_ch[:, 1::2] = c[:, 1::2]  # Нечётные = V
    
    # Интерполяция соседних пикселей для плавности цвета
    u_ch = (np.roll(u_ch, -1, axis=1) + u_ch + np.roll(u_ch, 1, axis=1)) / 3.0
    v_ch = (np.roll(v_ch, -1, axis=1) + v_ch + np.roll(v_ch, 1, axis=1)) / 3.0
    
    # Конвертация в RGB
    r = np.clip(y + 1.402 * (v_ch - 128), 0, 255).astype(np.uint8)
    g = np.clip(y - 0.344136 * (u_ch - 128) - 0.714136 * (v_ch - 128), 0, 255).astype(np.uint8)
    b = np.clip(y + 1.772 * (u_ch - 128), 0, 255).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)

def uyvy_to_rgb_fast(data, width, height):
    """
    Быстрая UYVY to RGB конвертация без интерполяции.
    Используется для высоких разрешений.
    """
    y = data[:, :, 1].astype(np.float64)
    u = data[:, :, 0].astype(np.float64)
    
    # Простая конвертация (менее точная, но быстрая)
    r = np.clip(y + 1.772 * (u - 128), 0, 255).astype(np.uint8)
    g = np.clip(y - 0.532 * (u - 128), 0, 255).astype(np.uint8)
    b = np.clip(y + 1.402 * (u - 128), 0, 255).astype(np.uint8)
    
    return np.stack([r, g, b], axis=-1)
