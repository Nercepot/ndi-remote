"""Check metrics after TCP commands."""
import http.client
import json

c = http.client.HTTPConnection('127.0.0.1', 18680)
c.request('GET', '/metrics')
r = c.getresponse()
m = json.loads(r.read())
c.close()

print('=== Post-Command Metrics ===')
print(f'Uptime: {m["uptime_seconds"]:.0f}s')
print(f'FPS: {m["performance"]["avg_fps_10s"]:.1f}')
print(f'Frames: {m["performance"]["total_frames"]}')
print(f'NDI Sources: {m["ndi"]["sources_count"]}')
for s in m['ndi']['sources'][:3]:
    print(f'  - {s}')
print(f'Program: {m["ndi"]["program_source"]}')
print(f'Preview: {m["ndi"]["preview_source"]}')
print(f'GPU: {m["gpu"]["gpu_name"]}')
print(f'Errors: {m["errors"]["count"]}')
print(f'Warnings: {m["warnings"]["count"]}')
