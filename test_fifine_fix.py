"""Test Fifine controller and detect fixes."""
from fifine_controller import get_fifine_controller
from video_accelerator.detect import detect_all

print('=== Testing Fixes ===')
ctrl = get_fifine_controller()
info = ctrl.get_device_info() if ctrl else {}
print('Controller:', info)

gpu, cpu = detect_all()
cores = cpu.get('cores', 0)
print(f'CPU cores: {cores}')
print('=== Done ===')
