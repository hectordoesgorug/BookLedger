"""Win32-owned file and folder pickers for the desktop."""

import ctypes as C
from ctypes import wintypes as W
from pathlib import Path

user = C.WinDLL("user32", use_last_error=True)


class OpenFileName(C.Structure):
    _fields_ = [
        ("size", W.DWORD),
        ("owner", W.HWND),
        ("instance", W.HINSTANCE),
        ("filter", W.LPCWSTR),
        ("custom_filter", W.LPWSTR),
        ("custom_size", W.DWORD),
        ("filter_index", W.DWORD),
        ("file", W.LPWSTR),
        ("file_size", W.DWORD),
        ("file_title", W.LPWSTR),
        ("title_size", W.DWORD),
        ("initial_dir", W.LPCWSTR),
        ("title", W.LPCWSTR),
        ("flags", W.DWORD),
        ("offset", W.WORD),
        ("extension", W.WORD),
        ("default_ext", W.LPCWSTR),
        ("data", W.LPARAM),
        ("hook", C.c_void_p),
        ("template", W.LPCWSTR),
        ("reserved", C.c_void_p),
        ("reserved_word", W.DWORD),
        ("flags_ex", W.DWORD),
    ]


class BrowseInfo(C.Structure):
    _fields_ = [
        ("owner", W.HWND),
        ("root", C.c_void_p),
        ("display_name", W.LPWSTR),
        ("title", W.LPCWSTR),
        ("flags", W.UINT),
        ("callback", C.c_void_p),
        ("data", W.LPARAM),
        ("image", C.c_int),
    ]


def choose_file(owner, folder, title, filters, default="", save=False, extension=None):
    value = C.create_unicode_buffer(32768)
    value.value = default
    spec = OpenFileName()
    spec.size = C.sizeof(spec)
    spec.owner = owner
    spec.filter = filters
    spec.file = C.cast(value, W.LPWSTR)
    spec.file_size = len(value)
    spec.initial_dir = str(folder)
    spec.title = title
    spec.default_ext = extension
    spec.flags = (
        0x00080000 | 0x00000800 | 0x00000008 | (0x00000002 if save else 0x00001000)
    )
    comdlg = C.WinDLL("comdlg32", use_last_error=True)
    pick = comdlg.GetSaveFileNameW if save else comdlg.GetOpenFileNameW
    if pick(C.byref(spec)):
        return Path(value.value)
    error = comdlg.CommDlgExtendedError()
    if error:
        raise OSError(f"Windows file picker error {error:#x}")
    return None


def choose_folder(owner):
    shell = C.WinDLL("shell32")
    ole = C.WinDLL("ole32")
    shell.SHBrowseForFolderW.argtypes = [C.POINTER(BrowseInfo)]
    shell.SHBrowseForFolderW.restype = C.c_void_p
    shell.SHGetPathFromIDListW.argtypes = [C.c_void_p, W.LPWSTR]
    shell.SHGetPathFromIDListW.restype = W.BOOL
    ole.CoTaskMemFree.argtypes = [C.c_void_p]
    initialized = ole.CoInitializeEx(None, 2)
    try:
        display = C.create_unicode_buffer(260)
        info = BrowseInfo()
        info.owner = owner
        info.display_name = C.cast(display, W.LPWSTR)
        info.title = "Choose folder"
        info.flags = 1 | 0x40
        result = shell.SHBrowseForFolderW(C.byref(info))
        if result:
            try:
                path = C.create_unicode_buffer(260)
                if shell.SHGetPathFromIDListW(result, path):
                    return Path(path.value)
            finally:
                ole.CoTaskMemFree(result)
        return None
    finally:
        if initialized in (0, 1):
            ole.CoUninitialize()
