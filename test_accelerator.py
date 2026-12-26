"""Test video accelerator."""
from video_accelerator.detect import detect_all
from video_accelerator import get_accelerator

print('=== Testing Video Accelerator ===')
gpu, cpu = detect_all()
print(f'GPU CUDA: {gpu.get("cuda_available", False)}')
print(f'GPU OpenCL: {gpu.get("opencl_available", False)}')

acc = get_accelerator()
if acc:
    print(f'Accelerator: {acc.name}')
    print(f'Description: {acc.description}')
    print(f'Available: {acc.is_available()}')
    
    # Тест конвертации
    import numpy as np
    test_data = np.random.randint(0, 255, (480, 640, 2), dtype=np.uint8)
    result = acc.convert_yuv_to_rgb(test_data, 640, 480)
    print(f'Convert result: {result.shape if result is not None else None}')
else:
    print('No accelerator available')

print('=== Test complete ===')
