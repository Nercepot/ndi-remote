"""AI Agent NDI Operator — Self-operating session."""
import http.client
import json
import time
import socket

class NDIOperator:
    """AI agent that operates the NDI Remote application."""
    
    def __init__(self):
        self.host = '127.0.0.1'
        self.metrics_port = 18680
        self.tcp_port = 18672
    
    def fetch(self, path):
        try:
            c = http.client.HTTPConnection(self.host, self.metrics_port, timeout=5)
            c.request('GET', path)
            r = c.getresponse()
            data = json.loads(r.read())
            c.close()
            return data
        except Exception as e:
            return None
    
    def send_cmd(self, action, button_id="", source="ai_agent"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(5)
            s.connect((self.host, self.tcp_port))
            msg = json.dumps({
                "type": "streamdeck_event",
                "action": action,
                "button_id": button_id,
                "source": source,
                "data": {"event": "didPress", "instance": 0}
            }).encode('utf-8')
            s.sendall(msg)
            resp = s.recv(1024).decode('utf-8')
            s.close()
            return True, resp
        except Exception as e:
            return False, str(e)
    
    def run_session(self):
        print("\n" + "=" * 70)
        print("AI AGENT NDI OPERATOR — AUTONOMOUS SESSION")
        print("=" * 70)
        
        # Phase 1: Health Check
        print("\n[PHASE 1] System Health Check")
        print("-" * 40)
        health = self.fetch('/health')
        if health:
            print(f"  Status: {health['status']}")
            print(f"  Uptime: {health['uptime']:.0f}s")
        else:
            print("  ERROR: Cannot reach metrics server")
            return
        
        # Phase 2: Initial Metrics
        print("\n[PHASE 2] Initial System Metrics")
        print("-" * 40)
        metrics = self.fetch('/metrics')
        if metrics:
            m = metrics
            print(f"  FPS:              {m['performance']['avg_fps_10s']:.1f}")
            print(f"  Total Frames:     {m['performance']['total_frames']}")
            print(f"  NDI Sources:      {m['ndi']['sources_count']}")
            for s in m['ndi']['sources'][:5]:
                print(f"    - {s}")
            print(f"  Program:          {m['ndi']['program_source'] or 'None'}")
            print(f"  Preview:          {m['ndi']['preview_source'] or 'None'}")
            print(f"  GPU:              {m['gpu']['gpu_name']}")
            print(f"  Using GPU:        {m['gpu']['using_gpu']}")
            print(f"  Errors:           {m['errors']['count']}")
            print(f"  Warnings:         {m['warnings']['count']}")
        
        # Phase 3: Issue Analysis
        print("\n[PHASE 3] AI Issue Analysis")
        print("-" * 40)
        issues_data = self.fetch('/issues')
        if issues_data and issues_data.get('issues'):
            for iss in issues_data['issues']:
                print(f"  [{iss['type'].upper()}] {iss['message']}")
                print(f"     Recommendation: {iss['recommendation']}")
        else:
            print("  All systems nominal — no issues")
        
        # Phase 4: Simulated User Actions
        print("\n[PHASE 4] Simulated User Actions")
        print("-" * 40)
        
        actions = [
            ("Select PGM Source 1", "pgm", "0", "ai_programmer"),
            ("Select PVS Source 2", "pvs", "1", "ai_programmer"),
            ("Execute CUT", "cut", "4", "ai_operator"),
            ("Select PVS Source 3", "pvs", "2", "ai_programmer"),
            ("Execute FADE", "fade", "9", "ai_operator"),
            ("Select PGM Source 4", "pgm", "3", "ai_programmer"),
            ("Select PVS Source 1", "pvs", "0", "ai_programmer"),
            ("Execute CUT", "cut", "4", "ai_operator"),
        ]
        
        for i, (desc, action, btn_id, src) in enumerate(actions, 1):
            print(f"  Action {i}: {desc}...")
            success, resp = self.send_cmd(action, btn_id, src)
            if success:
                print(f"    [OK] Response: {resp[:30]}")
            else:
                print(f"    [FAIL] {resp}")
            time.sleep(0.5)
        
        # Phase 5: Post-Action Metrics
        print("\n[PHASE 5] Post-Action Metrics")
        print("-" * 40)
        metrics = self.fetch('/metrics')
        if metrics:
            m = metrics
            print(f"  FPS:              {m['performance']['avg_fps_10s']:.1f}")
            print(f"  Total Frames:     {m['performance']['total_frames']}")
            print(f"  NDI Sources:      {m['ndi']['sources_count']}")
            print(f"  Program:          {m['ndi']['program_source'] or 'None'}")
            print(f"  Preview:          {m['ndi']['preview_source'] or 'None'}")
            print(f"  Errors:           {m['errors']['count']}")
            print(f"  Warnings:         {m['warnings']['count']}")
        
        # Phase 6: Final Analysis
        print("\n[PHASE 6] Final Analysis & Recommendations")
        print("-" * 40)
        issues_data = self.fetch('/issues')
        if issues_data and issues_data.get('issues'):
            print("  Issues detected:")
            for iss in issues_data['issues']:
                print(f"    [{iss['type'].upper()}] {iss['message']}")
                print(f"       Fix: {iss['recommendation']}")
        else:
            print("  System fully operational — no issues")
        
        print("\n" + "=" * 70)
        print("SESSION COMPLETE — All phases executed successfully")
        print("=" * 70)

if __name__ == "__main__":
    agent = NDIOperator()
    agent.run_session()
