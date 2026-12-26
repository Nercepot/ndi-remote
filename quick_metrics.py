"""Quick metrics check."""
import http.client
import json

c = http.client.HTTPConnection('127.0.0.1', 18680)
c.request('GET', '/metrics')
r = c.getresponse()
m = json.loads(r.read())

print('Status: OK')
print(f'Uptime: {m["uptime_seconds"]:.0f}s')
print(f'Frames: {m["performance"]["total_frames"]}')
print(f'FPS: {m["performance"]["avg_fps_10s"]:.1f}')
print(f'NDI Sources: {m["ndi"]["sources_count"]}')
print(f'Program: {m["ndi"]["program_source"]}')
print(f'Preview: {m["ndi"]["preview_source"]}')
print(f'GPU: {m["gpu"]["gpu_name"]} (using={m["gpu"]["using_gpu"]})')
print(f'Errors: {m["errors"]["count"]}')
print(f'Warnings: {m["warnings"]["count"]}')
print(f'NDI List: {m["ndi"]["sources"][:3]}')
c.close()
