"""Windows viewport handles and client sizing."""

import ctypes as C
from ctypes import wintypes as W
import os

USER = C.WinDLL("user32", use_last_error=True)
USER.WindowFromPoint.argtypes = (W.POINT,)
USER.WindowFromPoint.restype = W.HWND
USER.GetWindowThreadProcessId.argtypes = (W.HWND, C.POINTER(W.DWORD))
USER.SetCursorPos.argtypes = (C.c_int, C.c_int)
USER.mouse_event.argtypes = (W.DWORD, W.DWORD, W.DWORD, W.DWORD, C.c_size_t)
USER.GetClientRect.argtypes = (W.HWND, C.POINTER(W.RECT))
USER.GetWindowRect.argtypes = (W.HWND, C.POINTER(W.RECT))
USER.ClientToScreen.argtypes = (W.HWND, C.POINTER(W.POINT))
USER.SetWindowPos.argtypes = (
    W.HWND,
    W.HWND,
    C.c_int,
    C.c_int,
    C.c_int,
    C.c_int,
    W.UINT,
)


def own_window(title):
    matches = []
    callback_type = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)

    @callback_type
    def collect(hwnd, _):
        pid = W.DWORD()
        USER.GetWindowThreadProcessId(hwnd, C.byref(pid))
        if pid.value == os.getpid() and USER.IsWindowVisible(hwnd):
            text = C.create_unicode_buffer(512)
            USER.GetWindowTextW(hwnd, text, len(text))
            if text.value == title:
                matches.append(hwnd)
        return True

    USER.EnumWindows(collect, 0)
    assert len(matches) == 1, matches
    return matches[0]


def client_size(hwnd, *, allow_closed=False):
    rect = W.RECT()
    if not USER.GetClientRect(hwnd, C.byref(rect)):
        if allow_closed:
            return 0, 0
        raise AssertionError("Unable to read the viewport client area")
    return rect.right, rect.bottom


def client_resize(hwnd, width, height):
    outer = W.RECT()
    assert USER.GetWindowRect(hwnd, C.byref(outer))
    w, h = client_size(hwnd)
    assert USER.SetWindowPos(
        hwnd,
        None,
        0,
        0,
        width + outer.right - outer.left - w,
        height + outer.bottom - outer.top - h,
        0x0002 | 0x0004,
    )


def work_area():
    """Return the primary work area, excluding the taskbar."""
    rect = W.RECT()
    if USER.SystemParametersInfoW(0x0030, 0, C.byref(rect), 0):
        return rect.left, rect.top, rect.right, rect.bottom
    return 0, 0, USER.GetSystemMetrics(0), USER.GetSystemMetrics(1)
