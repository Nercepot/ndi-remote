"""
NDI Broadcast Panel — Monitoring & Metrics
Сбор метрик для AI agent анализа состояния приложения.

Эндпоинты:
  GET http://127.0.0.1:18680/health      - Здоровье системы
  GET http://127.0.0.1:18680/metrics     - Все метрики
  GET http://127.0.0.1:18680/issues      - Проблемы и рекомендации
  GET http://127.0.0.1:18680/log?lines=50 - Последние строки логов
"""

import sys
import os
import json
import time
import threading
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
import platform
import psutil


class MetricsCollector:
    """Сборщик метрик для AI agent."""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.uptime = 0
        self.fps_history = []
        self.error_history = []
        self.warning_history = []
        self.last_frame_time = None
        self.frame_count = 0
        
        # Состояние приложения
        self.ndi_sources = []
        self.program_source = None
        self.preview_source = None
        self.using_gpu = False
        self.gpu_name = None
        
        # Логгер
        self.logger = logging.getLogger("MetricsCollector")
    
    def record_frame(self, frame_time=None):
        """Записывает метрику кадра."""
        if frame_time is None:
            frame_time = time.time()
        
        self.last_frame_time = frame_time
        self.frame_count += 1
        
        # Вычисляем FPS
        if len(self.fps_history) > 0:
            elapsed = frame_time - self.fps_history[-1]["time"]
            if elapsed > 0:
                fps = 1.0 / elapsed
                self.fps_history.append({
                    "time": frame_time,
                    "fps": fps,
                })
                # Оставляем только последние 100 записей
                if len(self.fps_history) > 100:
                    self.fps_history = self.fps_history[-100:]
    
    def record_error(self, error: str):
        """Записывает ошибку."""
        self.error_history.append({
            "time": datetime.now().isoformat(),
            "error": error,
        })
        # Оставляем только последние 50 ошибок
        if len(self.error_history) > 50:
            self.error_history = self.error_history[-50:]
    
    def record_warning(self, warning: str):
        """Записывает предупреждение."""
        self.warning_history.append({
            "time": datetime.now().isoformat(),
            "warning": warning,
        })
        # Оставляем только последние 50 предупреждений
        if len(self.warning_history) > 50:
            self.warning_history = self.warning_history[-50:]
    
    def get_uptime(self):
        """Возвращает время работы в секундах."""
        return (datetime.now() - self.start_time).total_seconds()
    
    def get_avg_fps(self):
        """Возвращает средний FPS за последние 10 секунд."""
        if not self.fps_history:
            return 0
        
        now = time.time()
        recent = [f for f in self.fps_history if now - f["time"] <= 10]
        
        if not recent:
            return 0
        
        return sum(f["fps"] for f in recent) / len(recent)
    
    def get_system_info(self):
        """Возвращает информацию о системе."""
        return {
            "os": platform.system(),
            "os_version": platform.version(),
            "processor": platform.processor(),
            "cpu_count": psutil.cpu_count(),
            "memory_total": psutil.virtual_memory().total,
            "memory_available": psutil.virtual_memory().available,
            "disk_free": self.get_disk_free(),
        }
    
    def get_disk_free(self):
        """Возвращает свободное место на диске."""
        try:
            usage = psutil.disk_usage('.')
            return {
                "total": usage.total,
                "free": usage.free,
                "percent_used": usage.percent,
            }
        except Exception:
            return {}
    
    def get_issues(self):
        """Анализирует проблемы и возвращает рекомендации."""
        issues = []
        
        # Проверка FPS
        avg_fps = self.get_avg_fps()
        if avg_fps < 20:
            issues.append({
                "type": "warning",
                "message": f"Low FPS: {avg_fps:.1f} (expected 30+)",
                "recommendation": "Try GPU acceleration or reduce video resolution",
            })
        
        # Проверка памяти
        mem = psutil.virtual_memory()
        if mem.percent > 90:
            issues.append({
                "type": "error",
                "message": f"High memory usage: {mem.percent}%",
                "recommendation": "Close other applications or increase RAM",
            })
        
        # Проверка диска
        disk = self.get_disk_free()
        if disk and disk["percent_used"] > 95:
            issues.append({
                "type": "error",
                "message": f"Low disk space: {disk['percent_used']}% used",
                "recommendation": "Free up disk space immediately",
            })
        
        # Проверка GPU
        if not self.using_gpu:
            issues.append({
                "type": "info",
                "message": "Not using GPU acceleration",
                "recommendation": "Install pyopencl for OpenCL acceleration",
            })
        
        # Проверка NDI источников
        if not self.ndi_sources:
            issues.append({
                "type": "warning",
                "message": "No NDI sources found",
                "recommendation": "Check NDI Runtime installation and network",
            })
        
        # Проверка ошибок
        if len(self.error_history) > 10:
            issues.append({
                "type": "error",
                "message": f"High error count: {len(self.error_history)}",
                "recommendation": "Check logs for repeated errors",
            })
        
        return issues
    
    def get_metrics(self):
        """Возвращает все метрики."""
        return {
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": self.get_uptime(),
            "system": self.get_system_info(),
            "performance": {
                "avg_fps_10s": self.get_avg_fps(),
                "total_frames": self.frame_count,
                "fps_history_count": len(self.fps_history),
            },
            "ndi": {
                "sources_count": len(self.ndi_sources),
                "sources": self.ndi_sources,
                "program_source": self.program_source,
                "preview_source": self.preview_source,
            },
            "gpu": {
                "using_gpu": self.using_gpu,
                "gpu_name": self.gpu_name,
            },
            "errors": {
                "count": len(self.error_history),
                "recent": self.error_history[-5:],
            },
            "warnings": {
                "count": len(self.warning_history),
                "recent": self.warning_history[-5:],
            },
        }


# Глобальный коллектор
_metrics = MetricsCollector()

# --- Интеграция с FIFINE D6 (плагин StreamDock SDK v2) ---
# _action_handler(payload) — вызывается из HTTP-потока при POST /action
# _state_provider(op, payload) — доступ приложения к состоянию (источники, конфиг)
_action_handler = None
_state_provider = None


def set_action_handler(fn):
    """Регистрирует обработчик действий от плагина FIFINE D6."""
    global _action_handler
    _action_handler = fn


def set_state_provider(fn):
    """Регистрирует провайдер состояния приложения."""
    global _state_provider
    _state_provider = fn


def get_metrics():
    """Возвращает глобальный коллектор метрик."""
    return _metrics


def set_metrics_source(source):
    """Устанавливает источник метрик."""
    global _metrics
    _metrics = source


class MetricsHandler(BaseHTTPRequestHandler):
    """HTTP handler для метрик и интеграции с FIFINE D6."""

    def _cors(self):
        """CORS: плагин работает в CEF-контексте приложения Fifine."""
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        """Preflight-запросы от плагина."""
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        """Обработчик GET запросов."""
        if self.path == "/health":
            self._send_json({"status": "ok", "uptime": _metrics.get_uptime()})
        
        elif self.path == "/metrics":
            self._send_json(_metrics.get_metrics())
        
        elif self.path == "/issues":
            self._send_json({
                "issues": _metrics.get_issues(),
                "timestamp": datetime.now().isoformat(),
            })
        
        elif self.path.startswith("/log?lines="):
            lines = int(self.path.split("=")[1])
            self._send_log(lines)

        elif self.path == "/sources":
            # NDI-источники для Property Inspector плагина
            data = {"sources": [], "program": None, "preview": None}
            if _state_provider:
                try:
                    data = _state_provider("get_sources") or data
                except Exception as e:
                    data = {"error": str(e)}
            self._send_json(data)

        elif self.path == "/config":
            # Конфигурация кнопок плагина
            data = {}
            if _state_provider:
                try:
                    data = _state_provider("get_config") or {}
                except Exception as e:
                    data = {"error": str(e)}
            self._send_json(data)

        else:
            self._send_error(404, "Not found")

    def do_POST(self):
        """POST /action — действия кнопок FIFINE D6."""
        if self.path == "/action":
            try:
                length = int(self.headers.get("Content-Length", 0))
                raw = self.rfile.read(length).decode("utf-8") if length else "{}"
                payload = json.loads(raw)
            except Exception as e:
                self._send_json({"status": "error", "error": f"bad json: {e}"})
                return
            action = payload.get("action")
            if not _action_handler:
                self._send_json({"status": "error", "error": "no action handler"})
                return
            try:
                ok = _action_handler(action, payload)
                self._send_json({"status": "ok", "action": action, "result": bool(ok)})
            except Exception as e:
                self._send_json({"status": "error", "action": action, "error": str(e)})
        else:
            self._send_error(404, "Not found")
    
    def _send_json(self, data):
        """Отправляет JSON ответ."""
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self._cors()
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2, ensure_ascii=False).encode())
    
    def _send_error(self, code, message):
        """Отправляет ошибку."""
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"error": message}).encode())
    
    def _send_log(self, lines=50):
        """Отправляет последние строки логов."""
        log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.log")
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                log_lines = f.readlines()[-lines:]
            self._send_json({"logs": log_lines})
        except Exception as e:
            self._send_error(500, str(e))
    
    def log_message(self, format, *args):
        """Переопределяем логирование."""
        pass  # Отключаем стандартное логирование


def start_metrics_server(port=18680):
    """Запускает сервер метрик."""
    try:
        server = HTTPServer(("127.0.0.1", port), MetricsHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print(f"Metrics server started on port {port}")
        return server
    except Exception as e:
        print(f"Metrics server error: {e}")
        return None


# API функции для вызова из приложения
def update_metrics(ndi_sources=None, program_source=None, preview_source=None):
    """Обновляет метрики из приложения."""
    if ndi_sources is not None:
        # Поддержка разных форматов: dict, list of dicts, list of objects, list of strings
        if isinstance(ndi_sources, dict):
            # DemoNDIManager.get_sources() возвращает dict
            _metrics.ndi_sources = list(ndi_sources.keys())
        elif isinstance(ndi_sources, list) and len(ndi_sources) > 0:
            first = ndi_sources[0]
            if isinstance(first, dict):
                _metrics.ndi_sources = [s.get("source_name", s.get("name", "")) for s in ndi_sources]
            elif hasattr(first, 'source_name'):
                _metrics.ndi_sources = [s.source_name for s in ndi_sources]
            else:
                _metrics.ndi_sources = [str(s) for s in ndi_sources]
        elif isinstance(ndi_sources, list):
            _metrics.ndi_sources = []
    if program_source:
        _metrics.program_source = program_source
    if preview_source:
        _metrics.preview_source = preview_source


def record_frame_metrics():
    """Записывает метрики кадра."""
    _metrics.record_frame()


def record_error_metrics(error):
    """Записывает ошибку."""
    _metrics.record_error(error)


def record_warning_metrics(warning):
    """Записывает предупреждение."""
    _metrics.record_warning(warning)


def set_gpu_metrics(accelerator):
    """Устанавливает GPU метрики."""
    if accelerator:
        _metrics.using_gpu = True
        _metrics.gpu_name = accelerator.name
    else:
        _metrics.using_gpu = False
        _metrics.gpu_name = None


if __name__ == "__main__":
    print("=== Metrics Collector ===")
    server = start_metrics_server()
    
    if server:
        print("Server running. Test with:")
        print("  curl http://127.0.0.1:18680/health")
        print("  curl http://127.0.0.1:18680/metrics")
        print("  curl http://127.0.0.1:18680/issues")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            server.shutdown()
    else:
        print("Server failed to start")
