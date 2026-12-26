"""Comprehensive final check with NDI 6 Tools."""
import http.client
import json
import socket
import time

def fetch(path):
    c = http.client.HTTPConnection('127.0.0.1', 18680, timeout=5)
    c.request('GET', path)
    r = c.getresponse()
    return json.loads(r.read())

def send_cmd(action, btn_id="", src="final_test"):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(('127.0.0.1', 18672))
        msg = json.dumps({
            "type": "streamdeck_event",
            "action": action,
            "button_id": btn_id,
            "source": src,
            "data": {"event": "didPress", "instance": 0, "button_id": btn_id}
        }).encode('utf-8')
        s.sendall(msg)
        resp = s.recv(1024).decode('utf-8')
        s.close()
        return True, resp
    except Exception as e:
        return False, str(e)

print("=" * 70)
print("COMPREHENSIVE FINAL CHECK")
print("NDI 6 Tools: D:\\NDI\\NDI 6 Tools\\NDI 6 Tools")
print("=" * 70)

# 1. Health
print("\n[1] HEALTH CHECK")
print("-" * 50)
health = fetch('/health')
print(f"Status: {health['status']}")
print(f"Uptime: {health['uptime']:.0f}s")

# 2. Metrics
print("\n[2] SYSTEM METRICS")
print("-" * 50)
m = fetch('/metrics')
print(f"FPS:              {m['performance']['avg_fps_10s']:.1f}")
print(f"Total Frames:     {m['performance']['total_frames']}")
print(f"NDI Sources:      {m['ndi']['sources_count']}")
for s in m['ndi']['sources'][:5]:
    print(f"  - {s}")
print(f"Program:          {m['ndi']['program_source'] or 'None'}")
print(f"Preview:          {m['ndi']['preview_source'] or 'None'}")
print(f"GPU:              {m['gpu']['gpu_name']}")
print(f"Using GPU:        {m['gpu']['using_gpu']}")
print(f"Errors:           {m['errors']['count']}")
print(f"Warnings:         {m['warnings']['count']}")

# 3. TCP Commands
print("\n[3] TCP COMMANDS (PGM/PVS/CUT/FADE)")
print("-" * 50)
all_ok = True
for i in range(1, 5):
    ok, _ = send_cmd("pgm", str(i-1), f"pgm_{i}")
    status = "OK" if ok else "FAIL"
    print(f"  PGM #{i}: {status}")
    if not ok: all_ok = False

for i in range(1, 5):
    ok, _ = send_cmd("pvs", str(i-1), f"pvs_{i}")
    status = "OK" if ok else "FAIL"
    print(f"  PVS #{i}: {status}")
    if not ok: all_ok = False

ok, _ = send_cmd("cut", "4")
print(f"  CUT: {'OK' if ok else 'FAIL'}")
if not ok: all_ok = False

ok, _ = send_cmd("fade", "9")
print(f"  FADE: {'OK' if ok else 'FAIL'}")
if not ok: all_ok = False

print(f"\n  Result: {'ALL OK' if all_ok else 'SOME FAILED'}")

# 4. Issues
print("\n[4] AI ISSUE ANALYSIS")
print("-" * 50)
issues = fetch('/issues')
if issues.get('issues'):
    for iss in issues['issues']:
        print(f"  [{iss['type'].upper()}] {iss['message']}")
        print(f"     Fix: {iss['recommendation']}")
else:
    print("  No issues detected!")

# 5. Summary
print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"NDI Sources:        {m['ndi']['sources_count']}")
print(f"Program Source:     {m['ndi']['program_source'] or 'None'}")
print(f"Preview Source:     {m['ndi']['preview_source'] or 'None'}")
print(f"TCP Commands:       {'ALL OK' if all_ok else 'SOME FAILED'}")
print(f"GPU Acceleration:   {m['gpu']['gpu_name']}")
print(f"Errors:             {m['errors']['count']}")
print(f"Warnings:           {m['warnings']['count']}")
print("=" * 70)
print("CHECK COMPLETE")
print("=" * 70)
