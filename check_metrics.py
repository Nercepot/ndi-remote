"""Check live metrics."""
import http.client
import json

c = http.client.HTTPConnection('127.0.0.1', 18680)

# Metrics
c.request('GET', '/metrics')
r = c.getresponse()
m = json.loads(r.read())
print('=== LIVE METRICS ===')
print(f'Uptime: {m["uptime_seconds"]:.1f}s')
print(f'FPS: {m["performance"]["avg_fps_10s"]:.1f}')
print(f'Frames: {m["performance"]["total_frames"]}')
print(f'NDI Sources: {m["ndi"]["sources_count"]}')
for s in m['ndi']['sources']:
    print(f'  - {s}')
print(f'Program: {m["ndi"]["program_source"]}')
print(f'Preview: {m["ndi"]["preview_source"]}')
print(f'GPU: {m["gpu"]["gpu_name"]} (using={m["gpu"]["using_gpu"]})')
print(f'Errors: {m["errors"]["count"]}')
print(f'Warnings: {m["warnings"]["count"]}')
print()

# Issues
c.request('GET', '/issues')
r = c.getresponse()
i = json.loads(r.read())
print('=== AI ISSUES ===')
for iss in i['issues']:
    print(f'[{iss["type"].upper()}] {iss["message"]}')
    print(f'  => {iss["recommendation"]}')
    print()

c.close()
