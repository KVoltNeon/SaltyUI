"""Capture client pixels from our own native demos for manual review on Windows."""
import binascii
import ctypes as c
from ctypes import wintypes as w
import struct
import time
import zlib

from windows_smoke import ROOT, exercise, gdi, pixel, rect, send_key, user, wait_for, windows

gdi.CreateCompatibleDC.argtypes = [w.HDC]
gdi.CreateCompatibleDC.restype = w.HDC
gdi.DeleteDC.argtypes = [w.HDC]
gdi.DeleteObject.argtypes = [w.HANDLE]
gdi.SelectObject.argtypes = [w.HDC, w.HANDLE]
gdi.SelectObject.restype = w.HANDLE
gdi.CreateDIBSection.argtypes = [w.HDC, c.c_void_p, w.UINT, c.POINTER(c.c_void_p), w.HANDLE, w.DWORD]
gdi.CreateDIBSection.restype = w.HBITMAP
gdi.BitBlt.argtypes = [w.HDC, c.c_int, c.c_int, c.c_int, c.c_int, w.HDC, c.c_int, c.c_int, w.DWORD]


def chunk(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", binascii.crc32(name + data))


def capture(proc, hwnd, name, *, origin=None):
    if hwnd not in windows(proc.pid).values():
        raise RuntimeError("The requested demo window has closed")
    width, height = rect(hwnd)
    info = c.create_string_buffer(struct.pack("<IiiHH24x", 40, width, -height, 1, 32))
    data = c.c_void_p()
    owner = hwnd if origin is None else None
    sx, sy = (0, 0) if origin is None else (origin.x, origin.y)
    source = user.GetDC(owner)
    target = gdi.CreateCompatibleDC(source)
    bitmap = gdi.CreateDIBSection(source, info, 0, c.byref(data), None, 0)
    previous = gdi.SelectObject(target, bitmap)
    try:
        if not source or not target or not bitmap or not previous:
            raise c.WinError()
        if not gdi.BitBlt(target, 0, 0, width, height, source, sx, sy, 0x00CC0020):
            raise c.WinError()
        gdi.GdiFlush()
        bgr = c.string_at(data, width * height * 4)
    finally:
        gdi.SelectObject(target, previous)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(target)
        user.ReleaseDC(owner, source)
    rgb = bytearray(width * height * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgr[2::4], bgr[1::4], bgr[0::4]
    stride = 3 * width
    rows = b"".join(b"\0" + rgb[i:i + stride] for i in range(0, len(rgb), stride))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    path = ROOT / "build" / (name + ".png")
    path.write_bytes(png + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    print(path, width, height)


def demo(name, expected, sample):
    def run(proc, window):
        s = user.GetDpiForWindow(window) / 96
        wait_for(proc, lambda: pixel(window, round(sample[0]*s), round(sample[1]*s)) == expected)
        if name == "data":
            send_key(window, 35)
            wait_for(proc, lambda: pixel(window, round(20*s), round(582*s)) == 0xffe4d4)
        time.sleep(.2)
        capture(proc, window, name)
    return run


def workspace(proc, window):
    inspector = wait_for(proc, lambda: windows(proc.pid).get("SaltyUI Inspector"))
    s = user.GetDpiForWindow(window) / 96
    wait_for(proc, lambda: pixel(inspector, round(35*s), round(260*s)) in (0xbc5826, 0xa44919))
    if not user.MoveWindow(window, 30, 30, int(636*s), int(509*s), True):
        raise c.WinError()
    if not user.MoveWindow(inspector, int(700*s), 30, int(366*s), int(361*s), True):
        raise c.WinError()
    time.sleep(.3)
    capture(proc, window, "workspace")
    capture(proc, inspector, "inspector")


if __name__ == "__main__":
    exercise("editor", "SaltyUI Editor", demo("editor", 0xfff5f0, (60, 92)))
    exercise("data", "SaltyUI Data", demo("data", 0xffe4d4, (20, 122)))
    exercise("workspace", "SaltyUI Workspace", workspace)
    exercise("gallery", "SaltyUI Gallery", demo("gallery", 0xfbf6f3, (42, 160)))
