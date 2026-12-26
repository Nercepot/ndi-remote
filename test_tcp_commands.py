"""Test PGM/PVS TCP commands."""
import socket
import json
import time

HOST = '127.0.0.1'
TCP_PORT = 18672

def send_cmd(action, button_id="", source="test"):
    """Отправляет TCP команду."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect((HOST, TCP_PORT))
        
        msg = json.dumps({
            "type": "streamdeck_event",
            "action": action,
            "button_id": button_id,
            "source": source,
            "data": {"event": "didPress", "instance": 0, "button_id": button_id}
        }).encode('utf-8')
        
        s.sendall(msg)
        resp = s.recv(1024).decode('utf-8')
        s.close()
        return True, resp
    except Exception as e:
        return False, str(e)

print("=== Testing PGM/PVS Commands ===\n")

# Test PGM buttons
for i in range(1, 5):
    btn_id = str(i - 1)
    success, resp = send_cmd("pgm", btn_id, f"pgm_test_{i}")
    status = "OK" if success else "FAIL"
    print(f"[{status}] PGM #{i} (button_id={btn_id}) -> {resp[:50]}")
    time.sleep(0.3)

print()

# Test PVS buttons
for i in range(1, 5):
    btn_id = str(i - 1)
    success, resp = send_cmd("pvs", btn_id, f"pvs_test_{i}")
    status = "OK" if success else "FAIL"
    print(f"[{status}] PVS #{i} (button_id={btn_id}) -> {resp[:50]}")
    time.sleep(0.3)

print()

# Test CUT and FADE
success, resp = send_cmd("cut", "4", "cut_test")
print(f"[{'OK' if success else 'FAIL'}] CUT (button_id=4) -> {resp[:50]}")

success, resp = send_cmd("fade", "9", "fade_test")
print(f"[{'OK' if success else 'FAIL'}] FADE (button_id=9) -> {resp[:50]}")

print("\n=== Test Complete ===")
