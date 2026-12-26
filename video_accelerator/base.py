"""
Базовый интерфейс видеоускорителя.
"""

from abc import ABC, abstractmethod


class VideoAccelerator(ABC):
    """Базовый класс для видеоускорителей."""
    
    @abstractmethod
    def convert_yuv_to_rgb(self, yuv_data, width, height):
        """
        Конвертирует YUV в RGB.
        
        Args:
            yuv_data: numpy array формы (height, width, 2) в формате UYVY
            width: ширина изображения
            height: высота изображения
        
        Returns:
            numpy array формы (height, width, 3) в RGB (uint8)
        """
        pass
    
    @abstractmethod
    def resize(self, img, width, height):
        """
        Изменяет размер изображения.
        
        Args:
            img: PIL Image или numpy array
            width: новая ширина
            height: новая высота
        
        Returns:
            PIL Image или numpy array нового размера
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Проверяет доступность ускорителя."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Название ускорителя."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Описание ускорителя."""
        pass
