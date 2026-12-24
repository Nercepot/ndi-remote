"""
Конфигурация и цветовая схема приложения.
"""

import sys
import os

# UTF-8 для Windows
if sys.platform == "win32":
    try:
        import locale
        locale.setlocale(locale.LC_ALL, "Russian_Russia.UTF-8")
    except Exception:
        pass
    # Принудительный UTF-8 для stdout (Python 3.7+)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")


# ============================================================
# Цветовая схема
# ============================================================

class Theme:
    """Цвета приложения."""
    BG_DARK      = "#1a1a2e"
    BG_MID       = "#16213e"
    BG_LIGHT     = "#0f3460"
    BG_HOVER     = "#1a3a5c"
    ACCENT       = "#e94560"
    SUCCESS      = "#00d2ff"
    TEXT_PRIMARY  = "#eaeaea"
    TEXT_SECONDARY = "#a0a0b0"
    BORDER       = "#2a2a4a"
    MUTE_BG      = "#ff4757"
    VIDEO_BG     = "#0a0a1a"
    CARD_BG      = "#1e1e3a"


# ============================================================
# Проверка зависимостей
# ============================================================

def check_dependencies():
    """Проверяет доступные зависимости.
    
    Returns:
        dict: Словарь с флагами доступных библиотек.
    """
    deps = {
        "tkinter": False,
        "pil": False,
        "ndi": False,
    }

    try:
        import tkinter
        deps["tkinter"] = True
    except ImportError:
        pass

    try:
        from PIL import Image, ImageDraw
        deps["pil"] = True
    except ImportError:
        pass

    try:
        import NDIlib as ndi
        deps["ndi"] = True
    except ImportError:
        pass

    return deps


def check_ndi_runtime():
    """Проверяет наличие NDI Runtime.
    
    Returns:
        bool: True если NDI Runtime найден.
    """
    import subprocess
    
    # Проверяем процессы NDI
    try:
        result = subprocess.run(
            ['tasklist', '/FI', 'IMAGENAME eq NDI*.exe'],
            capture_output=True, text=True, timeout=5
        )
        if 'NDI' in result.stdout:
            return True
    except Exception:
        pass

    # Проверяем DLL
    paths = [
        r"C:\Program Files\NDI\NDI Runtime\ndi.dll",
        r"C:\Program Files (x86)\NDI\NDI Runtime\ndi.dll",
    ]
    for p in paths:
        if os.path.exists(p):
            return True

    return False


def get_mode(deps):
    """Определяет режим работы приложения.
    
    Args:
        deps: Результат check_dependencies().
        
    Returns:
        str: "DEMO" или "LIVE".
    """
    if deps["ndi"]:
        return "LIVE"
    elif not deps["tkinter"]:
        return "ERROR"
    else:
        return "DEMO"
