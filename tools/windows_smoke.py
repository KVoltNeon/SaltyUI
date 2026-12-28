"""Black-box native tests. Uses only the Python standard library on Windows."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import time
import sys

user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32")
user.SetProcessDpiAwarenessContext(c.c_void_p(-4))
user.GetDC.restype = w.HDC
user.GetDC.argtypes = [w.HWND]
user.ReleaseDC.argtypes = [w.HWND, w.HDC]
gdi.GetPixel.argtypes = [w.HDC, c.c_int, c.c_int]
gdi.GetPixel.restype = w.DWORD
user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user.GetClientRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
user.GetDpiForWindow.argtypes = [w.HWND]
user.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
user.IsWindowVisible.argtypes = [w.HWND]
user.MoveWindow.argtypes = [w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.BOOL]
user.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
enum_handler = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
ROOT = Path(__file__).resolve().parents[1]

def windows(pid):
    result = {}
    @enum_handler
    def match(hwnd, _):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, c.byref(owner))
        if owner.value == pid and user.IsWindowVisible(hwnd):
            title = c.create_unicode_buffer(512)
            user.GetWindowTextW(hwnd, title, len(title))
            result[title.value] = hwnd
        return True
    user.EnumWindows(match, 0)
    return result

def wait_for(proc, read, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = read()
        if result:
            return result
        if proc.poll() is not None:
            raise RuntimeError(f"{proc.args} exited with {proc.returncode}")
        time.sleep(.008)
    raise TimeoutError(f"{proc.args}, windows {windows(proc.pid)}")

def post(hwnd, kind, key=0, pos=0):
    if not user.PostMessageW(hwnd, kind, key, pos):
        raise c.WinError(c.get_last_error())

def rect(hwnd):
    size = w.RECT()
    if not user.GetClientRect(hwnd, c.byref(size)):
        raise c.WinError(c.get_last_error())
    return size.right, size.bottom

def pixel(hwnd, x, y):
    dc = user.GetDC(hwnd)
    try:
        return gdi.GetPixel(dc, x, y)
    finally:
        user.ReleaseDC(hwnd, dc)

def click(hwnd, x, y):
    param = x | (y << 16)
    post(hwnd, 0x201, 1, param)
    post(hwnd, 0x202, 0, param)

def hello(proc, hwnd):
    width, height = rect(hwnd)
    scale = user.GetDpiForWindow(hwnd) / 96
    def sample():
        return pixel(hwnd, width // 2 - round(10*scale), height // 2 + round(17*scale))
    wait_for(proc, lambda: sample() == 0xffffff)
    click(hwnd, width//2, height//2 + round(17*scale))
    wait_for(proc, lambda: sample() == 0x88ad21)
    post(hwnd, 0x100, 32)
    post(hwnd, 0x101, 32)
    wait_for(proc, lambda: sample() == 0xffffff)
    assert user.MoveWindow(hwnd, 60, 60, 612, 420, True)
    wait_for(proc, lambda: rect(hwnd)[0] != width)
    width, height = rect(hwnd)
    wait_for(proc, lambda: sample() == 0xffffff)
    print(f"Switch pointer, keyboard, resize at {scale:.2f}x passed")

def exercise(name, title, check):
    proc = subprocess.Popen([str(ROOT / "build" / (name + ".exe"))])
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get(title))
        check(proc, hwnd)
        for h in windows(proc.pid).values():
            post(h, 0x10)
        assert proc.wait(8) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

if __name__ == "__main__":
    exercise("hello", "SaltyUI Lights", hello)
