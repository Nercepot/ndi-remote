#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NDI Virtual Remote Control Panel
=================================
Точка входа в приложение.
"""
import sys
import traceback


def _excepthook(exc_type, exc_value, exc_tb):
    """Глобальный перехватчик необработанных исключений — печатает трейс в stderr."""
    sys.stderr.write("FATAL EXCEPTION (main thread):\n")
    traceback.print_exception(exc_type, exc_value, exc_tb)
    sys.stderr.flush()


sys.excepthook = _excepthook

import tkinter as tk

from config import check_dependencies, get_mode, check_ndi_runtime

print("=" * 50)

# Проверяем зависимости
deps = check_dependencies()
mode = get_mode(deps)

if mode == "ERROR":
    print("ERROR: tkinter не установлен")
    sys.exit(1)

print(f"  NDI Virtual Remote Control — {mode} mode")
if deps.get("pil"):
    print("  PIL доступна")
else:
    print("  WARNING: PIL недоступна — ограниченная графика")
if mode == "LIVE":
    print("  INFO: NDI Runtime найден")
else:
    print("  INFO: Установите NDI Runtime для полной работы:")
    print("        https://www.newtek.com/ndi/tools/")

print("=" * 50)

# Запускаем приложение
from app import NDIRemoteApp
import tkinter as tk

root = tk.Tk()
app = NDIRemoteApp(root)
root.mainloop()
