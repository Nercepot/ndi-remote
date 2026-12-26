"""AI Agent Analysis — System Health Report."""
import http.client
import json

def fetch(path):
    c = http.client.HTTPConnection('127.0.0.1', 18680)
    c.request('GET', path)
    r = c.getresponse()
    return json.loads(r.read())

print("=" * 60)
print("AI AGENT HEALTH CHECK")
print("=" * 60)

# 1. Health
health = fetch('/health')
print(f"\n[HEALTH] Status: {health['status']}")
print(f"         Uptime: {health['uptime']:.0f}s")

# 2. Metrics
m = fetch('/metrics')
print(f"\n[PERFORMANCE]")
print(f"  FPS:        {m['performance']['avg_fps_10s']:.1f}")
print(f"  Frames:     {m['performance']['total_frames']}")
print(f"  FPS History: {m['performance']['fps_history_count']}")

print(f"\n[SYSTEM]")
sys = m['system']
print(f"  OS:         {sys['os']} {sys['os_version']}")
print(f"  CPU:        {sys['processor']} ({sys['cpu_count']} cores)")
mem = m['system']
print(f"  RAM Total:  {mem['memory_total'] // (1024**3)} GB")
print(f"  RAM Avail:  {mem['memory_available'] // (1024**3)} GB")
disk = m['system'].get('disk_free', {})
if disk:
    print(f"  Disk Free:  {disk['free'] // (1024**3)} GB ({100 - disk['percent_used']}% free)")

print(f"\n[NDI]")
print(f"  Sources:    {m['ndi']['sources_count']}")
for s in m['ndi']['sources']:
    print(f"    - {s}")
print(f"  Program:    {m['ndi']['program_source']}")
print(f"  Preview:    {m['ndi']['preview_source']}")

print(f"\n[GPU]")
print(f"  Using:      {m['gpu']['using_gpu']}")
print(f"  Name:       {m['gpu']['gpu_name']}")

print(f"\n[ERRORS]")
print(f"  Count:      {m['errors']['count']}")
for e in m['errors'].get('recent', []):
    print(f"    - {e['error']}")

print(f"\n[WARNINGS]")
print(f"  Count:      {m['warnings']['count']}")
for w in m['warnings'].get('recent', []):
    print(f"    - {w['warning']}")

# 3. Issues
issues = fetch('/issues')
print(f"\n[AI ANALYSIS]")
for iss in issues['issues']:
    icon = "[!]" if iss['type'] == 'warning' else "[ERR]" if iss['type'] == 'error' else "[INFO]"
    print(f"  {icon} {iss['message']}")
    print(f"     Fix: {iss['recommendation']}")

print("\n" + "=" * 60)
print("END OF REPORT")
print("=" * 60)
