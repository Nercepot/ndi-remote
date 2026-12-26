"""
Видеоускоритель для NDI Remote Control Panel.
Автоматический выбор: CUDA (если NVIDIA GPU) → CPU (fallback).
"""

import os
import sys


def get_accelerator(accel_type=None):
    """
    Создает видеоускоритель.
    
    Args:
        accel_type: 'cuda', 'cpu', или None для автовыбора
    
    Returns:
        Ускоритель или None если ничего не доступно
    """
    if accel_type is None:
        accel_type = os.environ.get("NDI_ACCELERATOR", "auto")
    
    # Автовыбор
    if accel_type == "auto":
        try:
            from video_accelerator.detect import get_accelerator_preference
            accel_type = get_accelerator_preference()
        except Exception:
            accel_type = "cpu"
    
    # CUDA (NVIDIA)
    if accel_type == "cuda":
        try:
            from video_accelerator.cuda import get_cuda_accelerator
            acc = get_cuda_accelerator()
            if acc and acc.is_available():
                print(f"VideoAccelerator: Using {acc.name} ({acc.description})")
                return acc
            else:
                print("VideoAccelerator: CUDA not available, trying OpenCL")
        except Exception as e:
            print(f"VideoAccelerator: CUDA error ({e}), trying OpenCL")
    
    # OpenCL (AMD/Intel/NVIDIA)
    if accel_type in ("opencl", "auto"):
        try:
            from video_accelerator.opencl import get_opencl_accelerator
            acc = get_opencl_accelerator()
            if acc and acc.is_available():
                print(f"VideoAccelerator: Using {acc.name} ({acc.description})")
                return acc
            else:
                print("VideoAccelerator: OpenCL not available, fallback to CPU")
        except Exception as e:
            print(f"VideoAccelerator: OpenCL error ({e}), fallback to CPU")
    
    # CPU fallback
    if accel_type == "cpu" or True:  # Всегда пробуем CPU
        try:
            from video_accelerator.cpu import get_cpu_accelerator
            acc = get_cpu_accelerator()
            print(f"VideoAccelerator: Using {acc.name} ({acc.description})")
            return acc
        except Exception as e:
            print(f"VideoAccelerator: CPU error ({e})")
    
    return None


def convert_yuv_to_rgb(accelerator, yuv_data, width, height):
    """
    Конвертирует YUV → RGB через ускоритель.
    
    Args:
        accelerator: VideoAccelerator instance
        yuv_data: numpy array (height, width, 2) UYVY
        width, height: размеры
    
    Returns:
        numpy array (height, width, 3) RGB
    """
    if accelerator:
        return accelerator.convert_yuv_to_rgb(yuv_data, width, height)
    else:
        # Fallback на старую конвертацию
        print("VideoAccelerator: No accelerator, using fallback")
        return None


def resize_image(accelerator, img, width, height):
    """
    Изменяет размер изображения через ускоритель.
    
    Args:
        accelerator: VideoAccelerator instance
        img: PIL Image или numpy array
        width, height: новые размеры
    
    Returns:
        PIL Image нового размера
    """
    if accelerator:
        return accelerator.resize(img, width, height)
    else:
        # Fallback на PIL
        try:
            from PIL import Image
            
            if isinstance(img, np.ndarray):
                img = Image.fromarray(img)
            
            ratio = min(width / img.width, height / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            return img.resize(new_size, Image.LANCZOS)
        except Exception:
            return None


# Импорт для удобства
try:
    import numpy as np
except ImportError:
    np = None
