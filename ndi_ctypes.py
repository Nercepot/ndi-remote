"""
NDI Capture через ctypes — обход бага ndi-python.
Использует NDI DLL напрямую для захвата кадров.
"""

import ctypes
import ctypes.util
import os
import sys
import time
import queue
import threading
from ctypes import *


# ============================================================
# NDI C Structures
# ============================================================

class NDIlib_Frequency_t(Structure):
    _fields_ = [
        ("Hz", c_uint32),
        ("denom", c_uint32),
    ]


class NDIlib_video_frame_t(Structure):
    _fields_ = [
        ("NDIlib_FourCC_type", c_uint32),
        ("frame_rate_N", c_int32),
        ("frame_rate_D", c_int32),
        ("frame_size_N", c_int32),
        ("frame_size_D", c_int32),
        ("picture_aspect_ratio", c_float),
        ("frame_rate", NDIlib_Frequency_t),
        ("picture_size", NDIlib_Frequency_t),
        ("interlace_scanning", c_int32),
        ("frame_type", c_int32),
        ("timecode", c_int64),
        ("p_data", c_char_p),
        ("l_linesize", c_int32),
    ]


class NDIlib_audio_frame_t(Structure):
    _fields_ = [
        ("NDIlib_FourCC_type", c_uint32),
        ("sample_rate", c_int32),
        ("channel_stride", c_int32),
        ("channels", c_int32),
        ("samples", c_int32),
        ("timecode", c_int64),
        ("p_data", c_void_p),
    ]


class NDIlib_text_frame_t(Structure):
    _fields_ = [
        ("NDIlib_FourCC_type", c_uint32),
        ("timecode", c_int64),
        ("pNDIlibFrameTypeText_data", c_char_p),
        ("pNDIlibFrameTypeText_file_name", c_char_p),
    ]


class NDIlib_data_frame_t(Structure):
    _fields_ = [
        ("NDIlib_FourCC_type", c_uint32),
        ("timecode", c_int64),
        ("pNDIlibFrameTypeData_data", c_char_p),
        ("data_size", c_int32),
        ("pNDIlibFrameTypeData_metadata", c_char_p),
    ]


class NDIlib_metadata_frame_t(Structure):
    _fields_ = [
        ("NDIlib_FourCC_type", c_uint32),
        ("timecode", c_int64),
        ("pNDIlibFrameTypeMetadata_data", c_char_p),
        ("length", c_int32),
    ]


class NDIlib_source_t(Structure):
    _fields_ = [
        ("p_name", c_char_p),
        ("p_ndi_name", c_char_p),
        ("p_groups", c_char_p),
        ("p_url_address", c_char_p),
    ]


class NDIlib_find_create_data_t(Structure):
    _fields_ = [
        ("allow_initial_connections", c_int),
        ("bandwidth", c_int),
        ("ndi_source_filter", c_char_p),
        ("grouping", c_char_p),
    ]


class NDIlib_find_wait_for_source_t(Structure):
    _fields_ = [
        ("no_sources", c_uint32),
        ("p_sources", POINTER(NDIlib_source_t)),
        ("time_in_ms", c_int32),
    ]


# NDI Frame types
FRAME_TYPE_VIDEO = 1
FRAME_TYPE_AUDIO = 2
FRAME_TYPE_METADATA = 3
FRAME_TYPE_DATA = 4

# NDI FourCC
FOURCC_BGRA = 0x00000001
FOURCC_RGBA = 0x00000002
FOURCC_RGBF = 0x00000003
FOURCC_YVYU = 0x00000004
FOURCC_YUV420 = 0x00000005

# NDI Bandwidth
BNDI_RATE_PARSE = -10
BNDI_RATE_H264 = -9
BNDI_RATE_JPEG = -8
BNDI_RATE_TOP = 8000000
BNDI_RATE_MIDI = -7
BNDI_RATE_DESIRED = 20000000
BNDI_RATE_DEFAULT = -6
BNDI_RATE_OFF = 0

# NDIlib instance types (void pointers)
class NDIlib_find_instance_t(c_void_p):
    pass


class NDIlib_recv_instance_t(c_void_p):
    pass


class NDIlib_send_instance_t(c_void_p):
    pass


# ============================================================
# NDI C Library Wrapper
# ============================================================

class NDICLibrary:
    """Прямой доступ к NDI DLL через ctypes."""

    def __init__(self, dll_path):
        self.dll = ctypes.CDLL(dll_path)
        self._setup_functions()

    def _setup_functions(self):
        """Настраиваем сигнатуры функций."""
        dll = self.dll

        # find_create_v2
        dll.NDIlib_find_create_v2.argtypes = []
        dll.NDIlib_find_create_v2.restype = NDIlib_find_instance_t

        # find_destroy
        dll.NDIlib_find_destroy.argtypes = [NDIlib_find_instance_t]
        dll.NDIlib_find_destroy.restype = None

        # find_wait_for_sources
        dll.NDIlib_find_wait_for_sources.argtypes = [NDIlib_find_instance_t, c_int]
        dll.NDIlib_find_wait_for_sources.restype = c_bool

        # find_get_current_sources
        dll.NDIlib_find_get_current_sources.argtypes = [NDIlib_find_instance_t]
        dll.NDIlib_find_get_current_sources.restype = POINTER(NDIlib_source_t)

        # find_get_no_sources
        dll.NDIlib_find_get_no_sources.argtypes = [NDIlib_find_instance_t]
        dll.NDIlib_find_get_no_sources.restype = c_uint32

        # recv_create_v3
        dll.NDIlib_recv_create_v3.argtypes = []
        dll.NDIlib_recv_create_v3.restype = NDIlib_recv_instance_t

        # recv_destroy
        dll.NDIlib_recv_destroy.argtypes = [NDIlib_recv_instance_t]
        dll.NDIlib_recv_destroy.restype = None

        # recv_connect
        dll.NDIlib_recv_connect.argtypes = [NDIlib_recv_instance_t, NDIlib_source_t]
        dll.NDIlib_recv_connect.restype = None

        # recv_capture_v3
        dll.NDIlib_recv_capture_v3.argtypes = [NDIlib_recv_instance_t, c_int, c_bool, c_bool, c_bool]
        dll.NDIlib_recv_capture_v3.restype = c_int

        # recv_free_video_v2
        dll.NDIlib_recv_free_video_v2.argtypes = [NDIlib_recv_instance_t, POINTER(NDIlib_video_frame_t)]
        dll.NDIlib_recv_free_video_v2.restype = None

        # get_version
        dll.NDIlib_get_version.argtypes = [POINTER(c_int), POINTER(c_int), POINTER(c_int)]
        dll.NDIlib_get_version.restype = None

        # IsRunning
        dll.NDIlib_IsRunning.argtypes = []
        dll.NDIlib_IsRunning.restype = c_bool

    def find_create(self, create_data=None):
        """Создаём инстанс поиска."""
        return self.dll.NDIlib_find_create_v2()

    def find_destroy(self, find_instance):
        """Уничтожаем инстанс поиска."""
        self.dll.NDIlib_find_destroy(find_instance)

    def find_wait_for_sources(self, find_instance, timeout_ms=250):
        """Ожидаем источники."""
        result = self.dll.NDIlib_find_wait_for_sources(find_instance, timeout_ms)
        if result:
            return self.find_get_current_sources(find_instance)
        return []

    def find_get_current_sources(self, find_instance):
        """Получаем текущие источники."""
        count = self.dll.NDIlib_find_get_no_sources(find_instance)
        if count == 0:
            return []
        sources_ptr = self.dll.NDIlib_find_get_current_sources(find_instance)
        sources = []
        for i in range(count):
            src = sources_ptr[i]
            sources.append({
                "name": ctypes.string_from_c(src.p_name).decode() if src.p_name else "",
                "ndi_name": ctypes.string_from_c(src.p_ndi_name).decode() if src.p_ndi_name else "",
                "groups": ctypes.string_from_c(src.p_groups).decode() if src.p_groups else "",
                "url_address": ctypes.string_from_c(src.p_url_address).decode() if src.p_url_address else "",
            })
        return sources

    def recv_create_v2(self, source):
        """Создаём приёмник (версия 2)."""
        recv = self.dll.NDIlib_recv_create_v3()
        # Connect to source
        source_struct = NDIlib_source_t()
        if isinstance(source, dict):
            source_struct.p_name = source.get("name", "").encode()
            source_struct.p_ndi_name = source.get("ndi_name", "").encode()
            source_struct.p_groups = source.get("groups", "").encode()
            source_struct.p_url_address = source.get("url_address", "").encode()
        self.dll.NDIlib_recv_connect(recv, source_struct)
        return recv

    def recv_create_v3(self):
        """Создаём приёмник (версия 3)."""
        return self.dll.NDIlib_recv_create_v3()

    def recv_destroy(self, recv_instance):
        """Уничтожаем приёмник."""
        self.dll.NDIlib_recv_destroy(recv_instance)

    def recv_capture_v2(self, recv_instance, timeout_ms=100):
        """Захватываем видео кадр (версия 2)."""
        frame = NDIlib_video_frame_t()
        result = self.dll.NDIlib_recv_capture_v3(recv_instance, timeout_ms, True, True, True)
        if result == 0:
            return None
        return frame

    def recv_capture_v3(self, recv_instance, timeout_ms=100, want_video=True, want_audio=True, want_metadata=True):
        """Захватываем кадр (версия 3)."""
        frame = NDIlib_video_frame_t()
        result = self.dll.NDIlib_recv_capture_v3(
            recv_instance, timeout_ms, want_video, want_audio, want_metadata
        )
        if result == 0:
            return None
        return frame

    def recv_free_video(self, recv_instance, frame):
        """Освобождаем видео кадр."""
        self.dll.NDIlib_recv_free_video_v2(recv_instance, frame)

    def recv_free_video_v2(self, recv_instance, frame):
        """Освобождаем видео кадр (версия 2)."""
        self.dll.NDIlib_recv_free_video_v2(recv_instance, frame)

    def send_create_v2(self, source):
        """Создаём отправитель."""
        source_struct = NDIlib_source_t()
        if isinstance(source, dict):
            source_struct.p_name = source.get("name", "").encode()
            source_struct.p_ndi_name = source.get("ndi_name", "").encode()
            source_struct.p_groups = source.get("groups", "").encode()
            source_struct.p_url_address = source.get("url_address", "").encode()
        return self.dll.NDIlib_send_create_v2(byref(source_struct))

    def send_destroy(self, send_instance):
        """Уничтожаем отправитель."""
        self.dll.NDIlib_send_destroy(send_instance)

    def send_send_video(self, send_instance, frame):
        """Отправляем видео кадр."""
        self.dll.NDIlib_send_send_video(send_instance, frame)

    def send_free_video(self, send_instance, frame):
        """Освобождаем видео кадр отправителя."""
        self.dll.NDIlib_send_free_video(send_instance, frame)

    def get_version(self):
        """Получаем версию NDI."""
        major = c_int()
        minor = c_int()
        patch = c_int()
        self.dll.NDIlib_get_version(byref(major), byref(minor), byref(patch))
        return f"{major.value}.{minor.value}.{patch.value}"

    def is_running(self):
        """Проверяем, запущен ли NDI."""
        return self.dll.NDIlib_IsRunning()


# ============================================================
# Поиск NDI DLL
# ============================================================

def find_ndi_dll():
    """Находим NDI DLL на системе."""
    # Сначала ищем в site-packages ndi-python
    candidates = [
        r"C:\Users\admin\AppData\Local\Programs\Python\Python314\Lib\site-packages\NDIlib\Processing.NDI.Lib.x64.dll",
        r"C:\Users\admin\AppData\Local\Programs\Python\Python313\Lib\site-packages\NDIlib\Processing.NDI.Lib.x64.dll",
        r"C:\Users\admin\AppData\Local\Programs\Python\Python312\Lib\site-packages\NDIlib\Processing.NDI.Lib.x64.dll",
        r"C:\Program Files\NDI\NDI Runtime\ndi.dll",
        r"C:\Program Files (x86)\NDI\NDI Runtime\ndi.dll",
        r"C:\Program Files\NDI\ndi.dll",
        r"C:\Program Files (x86)\NDI\ndi.dll",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    
    # Поиск в site-packages
    import site
    for site_pkg in site.getsitepackages():
        ndi_path = os.path.join(site_pkg, "NDIlib", "Processing.NDI.Lib.x64.dll")
        if os.path.exists(ndi_path):
            return ndi_path
    
    return None


def create_ndi_library():
    """Создаём NDI библиотеку."""
    dll_path = find_ndi_dll()
    if not dll_path:
        raise FileNotFoundError("NDI DLL not found. Install NDI Runtime.")
    return NDICLibrary(dll_path)


# ============================================================
# Тест
# ============================================================

if __name__ == "__main__":
    print("=== NDI Direct Capture Test ===")
    try:
        ndi = create_ndi_library()
        print(f"NDI DLL loaded: {ndi.dll._name}")
        print(f"Version: {ndi.get_version()}")
        print(f"Is running: {ndi.is_running()}")

        # Find sources
        print("\nFinding sources...")
        find = ndi.find_create()
        time.sleep(2)

        sources = ndi.find_get_current_sources(find)
        print(f"Found {len(sources)} sources:")
        for s in sources:
            print(f"  - {s['ndi_name']}")

        if sources:
            # Create receiver
            print("\nCreating receiver...")
            recv = ndi.recv_create_v2(sources[0])
            print(f"Receiver created: {recv}")

            # Capture frame
            print("Capturing frame...")
            for i in range(5):
                frame = ndi.recv_capture_v2(recv, 500)
                if frame:
                    print(f"  Frame #{i+1}: {frame.frame_rate_N}/{frame.frame_rate_D}, "
                          f"{frame.frame_size_N}x{frame.frame_size_D}, "
                          f"FourCC={frame.NDIlib_FourCC_type}")
                    print(f"  Data: {len(frame.p_data)} bytes")
                    ndi.recv_free_video(recv, frame)
                    break
                else:
                    print(f"  Frame #{i+1}: None")

            ndi.recv_destroy(recv)
            print("Receiver destroyed")

        ndi.find_destroy(find)
        print("\nDone!")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
