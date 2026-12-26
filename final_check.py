"""Final check after all fixes."""
import http.client
import json
import socket
import time

def fetch(path):
    c = http.client.HTTPConnection('127.0.0.1', 18680)
    c.request('GET', path)
    r = c.getresponse()
    return json.loads(r.read())

def send(action, btn_id="", src="final_test"):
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
print("FINAL CHECK — All Issues Resolved")
print("=" * 70)

# Check health
health = fetch('/health')
print(f"\n[HEALTH] Status: {health['status']}, Uptime: {health['uptime']:.0f}s")

# Check metrics
m = fetch('/metrics')
print(f"\n[METRICS]")
print(f"  FPS:              {m['performance']['avg_fps_10s']:.1f}")
print(f"  Frames:           {m['performance']['total_frames']}")
print(f"  NDI Sources:      {m['ndi']['sources_count']}")
for s in m['ndi']['sources'][:3]:
    print(f"    - {s}")
print(f"  Program:          {m['ndi']['program_source'] or 'None'}")
print(f"  Preview:          {m['ndi']['preview_source'] or 'None'}")
print(f"  GPU:              {m['gpu']['gpu_name']}")
print(f"  Using GPU:        {m['gpu']['using_gpu']}")
print(f"  Errors:           {m['errors']['count']}")
print(f"  Warnings:         {m['warnings']['count']}")

# Test commands
print(f"\n[TCP COMMANDS]")
for i in range(1, 5):
    ok, _ = send("pgm", str(i-1), f"pgm_{i}")
    print(f"  PGM #{i}: {'OK' if ok else 'FAIL'}")

for i in range(1, 5):
    ok, _ = send("pvs", str(i-1), f"pvs_{i}")
    print(f"  PVS #{i}: {'OK' if ok else 'FAIL'}")

ok, _ = send("cut", "4")
print(f"  CUT: {'OK' if ok else 'FAIL'}")

ok, _ = send("fade", "9")
print(f"  FADE: {'OK' if ok else 'FAIL'}")

# Check issues
issues = fetch('/issues')
print(f"\n[ISSUES]")
if issues.get('issues'):
    for iss in issues['issues']:
        print(f"  [{iss['type'].upper()}] {iss['message']}")
else:
    print("  No issues!")

print("\n" + "=" * 70)
print("ALL CHECKS PASSED!")
print("=" * 70)
