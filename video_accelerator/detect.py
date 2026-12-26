"""
Детектор железа — определяет доступные GPU и CPU.
"""

import os
import platform
import sys


def detect_gpu():
    """Определяет доступные GPU включая OpenCL."""
    gpu_info = {
        "nvidia": False,
        "amd": False,
        "intel": False,
        "cuda_available": False,
        "opencl_available": False,
        "opencl_devices": [],
        "cuda_version": None,
        "gpu_count": 0,
    }
    
    # Проверяем NVIDIA CUDA
    try:
        import pycuda.autoinit
        import pycuda.driver as cuda
        cuda.init()
        gpu_count = cuda.device_count()
        gpu_info["nvidia"] = gpu_count > 0
        gpu_info["cuda_available"] = gpu_count > 0
        gpu_info["gpu_count"] = gpu_count
        
        if gpu_count > 0:
            device = cuda.Device(0)
            prop = device.get_attributes()
            gpu_info["cuda_version"] = f"{prop['CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR']}.{prop['CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MINOR']}"
            gpu_info["gpu_name"] = device.name()
            print(f"GPU: {device.name()} (CUDA {gpu_info['cuda_version']})")
    except ImportError:
        print("pycuda not installed — CUDA not available")
    except Exception as e:
        print(f"GPU detection error: {e}")
    
    # Проверяем OpenCL (AMD/Intel/NVIDIA)
    try:
        import pyopencl as cl
        
        platforms = cl.get_platforms()
        devices = []
        
        for platform in platforms:
            dev_list = platform.get_devices()
            for dev in dev_list:
                if dev.type == cl.device_type.GPU:
                    devices.append({
                        "platform": platform.name,
                        "device": dev.name if hasattr(dev, 'name') else str(dev),
                        "type": "GPU",
                    })
                    gpu_info["opencl_available"] = True
                    gpu_info["opencl_devices"].append(devices[-1])
                    
                    # Определяем производителя
                    if "NVIDIA" in platform.name:
                        gpu_info["nvidia"] = True
                    elif "AMD" in platform.name or "Advanced Micro" in platform.name:
                        gpu_info["amd"] = True
                    elif "Intel" in platform.name:
                        gpu_info["intel"] = True
        
        if devices:
            print(f"OpenCL GPUs: {len(devices)} found")
            for dev in devices:
                print(f"  - {dev['platform']}: {dev['device']}")
    except ImportError:
        print("pyopencl not installed — OpenCL not available")
    except Exception as e:
        print(f"OpenCL detection error: {e}")
    
    return gpu_info


def detect_cpu():
    """Определяет CPU и SIMD инструкции."""
    cpu_info = {
        "model": "Unknown",
        "cores": 0,
        "simd": [],
    }
    
    try:
        cpu_info["model"] = platform.processor() or "Unknown"
        # Python 3.14+ использует os.cpu_count() вместо platform.cpu_count()
        try:
            cpu_info["cores"] = os.cpu_count() or 0
        except AttributeError:
            cpu_info["cores"] = platform.cpu_count() or 0
        
        # Проверяем SIMD
        if sys.platform == "win32":
            try:
                import ctypes
                kernel32 = ctypes.windll.kernel32
                features = []
                
                # SSE
                if kernel32.IsProcessorFeaturePresent(0):  # PF_MMX_INSTRUCTIONS_AVAILABLE
                    features.append("MMX")
                if kernel32.IsProcessorFeaturePresent(1):  # PF_SSE_INSTRUCTIONS_AVAILABLE
                    features.append("SSE")
                if kernel32.IsProcessorFeaturePresent(2):  # PF_SSE2_INSTRUCTIONS_AVAILABLE
                    features.append("SSE2")
                if kernel32.IsProcessorFeaturePresent(3):  # PF_SSE3_INSTRUCTIONS_AVAILABLE
                    features.append("SSE3")
                if kernel32.IsProcessorFeaturePresent(34):  # PF_SSSE3_INSTRUCTIONS_AVAILABLE
                    features.append("SSSE3")
                if kernel32.IsProcessorFeaturePresent(35):  # PF_SSE4_A_INSTRUCTIONS_AVAILABLE
                    features.append("SSE4A")
                if kernel32.IsProcessorFeaturePresent(36):  # PF_AVX_INSTRUCTIONS_AVAILABLE
                    features.append("AVX")
                if kernel32.IsProcessorFeaturePresent(37):  # PF_FMA4_INSTRUCTIONS_AVAILABLE
                    features.append("FMA4")
                if kernel32.IsProcessorFeaturePresent(38):  # PF_AVX2_INSTRUCTIONS_AVAILABLE
                    features.append("AVX2")
                
                cpu_info["simd"] = features
            except Exception:
                pass
        
        print(f"CPU: {cpu_info['model']} ({cpu_info['cores']} cores, SIMD: {', '.join(cpu_info['simd'])})")
    except Exception as e:
        print(f"CPU detection error: {e}")
    
    return cpu_info


def detect_all():
    """Полный детект железа."""
    print("\n=== Hardware Detection ===")
    gpu = detect_gpu()
    cpu = detect_cpu()
    print(f"GPU: {'Yes' if gpu['nvidia'] else 'No'}")
    print(f"CPU: {cpu['cores']} cores")
    print("==========================\n")
    
    return gpu, cpu


def get_accelerator_preference():
    """
    Определяет предпочтительный ускоритель.
    
    Порядок: CUDA (NVIDIA) → OpenCL (AMD/Intel/NVIDIA) → CPU
    """
    gpu, cpu = detect_all()
    
    if gpu["cuda_available"]:
        return "cuda"
    elif gpu["opencl_available"]:
        return "opencl"
    else:
        return "cpu"
