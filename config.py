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
# Цветовая схема — современный минималистичный дизайн
# ============================================================

class Theme:
    """Современная цветовая схема."""
    # Основные цвета
    BG_PRIMARY    = "#0F172A"      # Тёмно-синий фон
    BG_SECONDARY  = "#1E293B"      # Светлее для панелей
    BG_CARD       = "#334155"      # Карточки и элементы
    ACCENT        = "#3B82F6"      # Яркий синий акцент
    ACCENT_HOVER  = "#60A5FA"      # Светлее при наведении
    SUCCESS       = "#10B981"      # Зелёный для успеха
    WARNING       = "#F59E0B"      # Жёлтый для предупреждений
    ERROR         = "#EF4444"      # Красный для ошибок
    TEXT_PRIMARY  = "#F8FAFC"      # Белый текст
    TEXT_SECONDARY= "#94A3B8"      # Серый текст
    TEXT_MUTED    = "#64748B"      # Тёмно-серый
    BORDER        = "#475569"      # Границы
    PROGRAM       = "#EF4444"      # Красный для Program
    PREVIEW       = "#F59E0B"      # Жёлтый для Preview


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
