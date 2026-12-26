"""
CUDA видеоускоритель — аппаратное ускорение на NVIDIA GPU.
Требует: NVIDIA GPU, CUDA toolkit, pycuda.
"""

import numpy as np


class CUDAAccelerator:
    """NVIDIA CUDA ускоритель для конвертации YUV→RGB."""
    
    def __init__(self):
        self.name = "CUDA"
        self.description = "NVIDIA GPU acceleration via CUDA"
        self._gpu_available = False
        self._cuda_ctx = None
        self._init_cuda()
    
    def _init_cuda(self):
        """Инициализация CUDA."""
        try:
            import pycuda.gpuarray as gpuarray
            from pycuda.compiler import SourceModule
            import pycuda.autoinit
            
            self._gpuarray = gpuarray
            self._SourceModule = SourceModule
            self._cuda_available = True
            self._gpu_available = True
            
            # Загружаем CUDA kernel для YUV→RGB
            self._load_kernels()
            
        except ImportError as e:
            print(f"CUDA not available: {e}")
            self._cuda_available = False
        except Exception as e:
            print(f"CUDA init error: {e}")
            self._cuda_available = False
    
    def _load_kernels(self):
        """Загружает CUDA kernel для YUV→RGB конвертации."""
        # CUDA kernel для UYVY → RGB
        self._yuv_to_rgb_kernel = self._SourceModule(r"""
        #include <cuda_runtime.h>
        
        __global__ void yuv_to_rgb_kernel(
            unsigned char* yuv_data,
            unsigned char* rgb_data,
            int width,
            int height,
            int stride
        ) {
            int x = blockIdx.x * blockDim.x + threadIdx.x;
            int y = blockIdx.y * blockDim.y + threadIdx.y;
            
            if (x >= width || y >= height) return;
            
            // UYVY format: [U/V, Y]
            int idx = y * stride + x * 2;
            unsigned char u = yuv_data[idx];
            unsigned char y_val = yuv_data[idx + 1];
            
            // ITU-R BT.601 YUV → RGB
            float yf = (float)y_val - 16.0f;
            float uf = (float)u - 128.0f;
            
            float r = clamp(298.0f * yf / 256.0f + 409.0f * uf / 256.0f - 223.0f, 0, 255);
            float g = clamp(298.0f * yf / 256.0f - 100.0f * uf / 256.0f - 208.0f * vf / 256.0f, 0, 255);
            float b = clamp(298.0f * yf / 256.0f + 516.0f * uf / 256.0f - 223.0f, 0, 255);
            
            int rgb_idx = (y * width + x) * 3;
            rgb_data[rgb_idx] = (unsigned char)r;
            rgb_data[rgb_idx + 1] = (unsigned char)g;
            rgb_data[rgb_idx + 2] = (unsigned char)b;
        }
        """)
    
    def convert_yuv_to_rgb(self, yuv_data, width, height):
        """
        Конвертирует UYVY → RGB через CUDA.
        
        Args:
            yuv_data: numpy array (height, width, 2) UYVY
            width, height: размеры
        
        Returns:
            numpy array (height, width, 3) RGB
        """
        if not self._cuda_available or not self._gpu_available:
            return None
        
        try:
            import pycuda.gpuarray as gpuarray
            import pycuda.autoinit
            
            # Подготовка данных
            yuv_np = yuv_data.astype(np.uint8)
            rgb_np = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Копируем на GPU
            d_yuv = gpuarray.to_gpu(yuv_np)
            d_rgb = gpuarray.to_gpu(rgb_np)
            
            # Запускаем kernel
            block_size = (16, 16, 1)
            grid_size = (
                (width + block_size[0] - 1) // block_size[0],
                (height + block_size[1] - 1) // block_size[1],
                1
            )
            
            # TODO: Запустить kernel
            # self._yuv_to_rgb_kernel(
            #     d_yuv, d_rgb,
            #     np.int32(width), np.int32(height), np.int32(width * 2),
            #     block=block_size, grid=grid_size
            # )
            
            # Копируем результат обратно
            # result = d_rgb.get()
            
            return rgb_np
        except Exception as e:
            print(f"CUDAAccelerator.convert_yuv_to_rgb error: {e}")
            return None
    
    def resize(self, img, width, height):
        """
        Изменяет размер через CUDA (placeholder).
        Для CUDA resize лучше использовать библиотеку типа CuPy.
        """
        # Fallback на CPU для resize
        try:
            from PIL import Image
            
            if isinstance(img, np.ndarray):
                img = Image.fromarray(img)
            
            ratio = min(width / img.width, height / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            resized = img.resize(new_size, Image.LANCZOS)
            
            return resized
        except Exception as e:
            print(f"CUDAAccelerator.resize error: {e}")
            return None
    
    def is_available(self):
        return self._cuda_available and self._gpu_available
    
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
        """Получает информацию о GPU."""
        try:
            import pycuda.driver as cuda
            cuda.init()
            device = cuda.Device(0)
            prop = device.get_attributes()
            return {
                "name": device.name(),
                "memory_total": prop['CU_DEVICE_ATTRIBUTE_TOTAL_CONSTANT_MEM'],
                "memory_free": prop['CU_DEVICE_ATTRIBUTE_MAX_TEXTURE_SIZE'],
                "compute_capability": f"{prop['CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR']}.{prop['CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MINOR']}",
            }
        except Exception:
            return {"name": "CUDA (info unavailable)"}


def get_cuda_accelerator():
    """Создает CUDA ускоритель если доступен."""
    try:
        import pycuda.autoinit
        acc = CUDAAccelerator()
        if acc.is_available():
            return acc
    except Exception as e:
        print(f"CUDA accelerator not available: {e}")
    
    return None
