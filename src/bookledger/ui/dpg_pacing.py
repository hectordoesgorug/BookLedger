"""Windows message-aware idle wait for the Dear PyGui render loop."""

import ctypes as C
from ctypes import wintypes as W
import time


class FramePacer:
    def __init__(self, hwnd):
        self.hwnd = hwnd
        self.user = C.WinDLL("user32", use_last_error=True)
        self.kernel = C.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateEventW.argtypes = (C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR)
        self.kernel.CreateEventW.restype = W.HANDLE
        self.kernel.SetEvent.argtypes = (W.HANDLE,)
        self.kernel.CloseHandle.argtypes = (W.HANDLE,)
        self.user.GetForegroundWindow.restype = W.HWND
        self.user.IsIconic.argtypes = (W.HWND,)
        self.user.GetQueueStatus.argtypes = (W.UINT,)
        self.user.GetQueueStatus.restype = W.DWORD
        self.user.MsgWaitForMultipleObjectsEx.argtypes = (
            W.DWORD,
            C.POINTER(W.HANDLE),
            W.DWORD,
            W.DWORD,
            W.DWORD,
        )
        self.user.MsgWaitForMultipleObjectsEx.restype = W.DWORD
        self.event = self.kernel.CreateEventW(None, False, False, None)
        if not self.event:
            raise C.WinError(C.get_last_error())
        self.handles = (W.HANDLE * 1)(self.event)
        self.active_until = 0.0
        self.waits = 0
        self.message_wakes = 0
        self.worker_wakes = 0

    def signal(self):
        self.kernel.SetEvent(self.event)

    def wait(self, active=False):
        foreground = (
            self.user.GetForegroundWindow() == self.hwnd
            and not self.user.IsIconic(self.hwnd)
        )
        now = time.perf_counter()
        # Native input wakes the message wait and retains ordinary VSync rendering.
        if foreground and (active or (self.user.GetQueueStatus(0x407) >> 16)):
            self.active_until = now + 0.12
        if foreground and now < self.active_until:
            return
        # A periodic frame supports caret/hover repaint and restoration. Pending
        # native messages and completed work interrupt the timeout immediately.
        self.waits += 1
        result = self.user.MsgWaitForMultipleObjectsEx(
            1, self.handles, 100 if foreground else 250, 0x04FF, 0x0004
        )
        if result == 0:
            self.worker_wakes += 1
        elif result == 1:
            self.message_wakes += 1
            if foreground and (self.user.GetQueueStatus(0x407) >> 16):
                self.active_until = time.perf_counter() + 0.12
        elif result != 258:
            raise C.WinError(C.get_last_error())

    def close(self):
        self.kernel.CloseHandle(self.event)
