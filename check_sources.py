"""Check app sources."""
import http.client
import json

c = http.client.HTTPConnection('127.0.0.1', 18680)
c.request('GET', '/metrics')
r = c.getresponse()
m = json.loads(r.read())
c.close()

print(f'Sources count: {m["ndi"]["sources_count"]}')
print(f'Sources list: {m["ndi"]["sources"][:3]}')
print(f'Program: {m["ndi"]["program_source"]}')
print(f'Preview: {m["ndi"]["preview_source"]}')
print(f'Frames: {m["performance"]["total_frames"]}')
print(f'FPS: {m["performance"]["avg_fps_10s"]:.1f}')
