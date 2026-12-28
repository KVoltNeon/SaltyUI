"""Exercise Rune's Atlas release example on a Windows desktop at 96 DPI."""

import argparse
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from windows_smoke import ROOT, click, gdi, post, rect, user, wait_for, windows

DEFAULT = ROOT.parent / "SaltyUI-references/rune/target/release/examples/salty_premium.exe"
user.ClientToScreen.argtypes = [w.HWND, c.POINTER(w.POINT)]
user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]


def wheel(hwnd, delta):
    p = w.POINT(580, 560)
    # Refresh Rune's synthetic pointer location even on repeated events at
    # the same position. No system cursor movement or input to other apps.
    post(hwnd, 0x200, 0, (579 if delta < 0 else 581) | (p.y << 16))
    post(hwnd, 0x200, 0, p.x | (p.y << 16))
    if not user.ClientToScreen(hwnd, c.byref(p)):
        raise c.WinError(c.get_last_error())
    post(hwnd, 0x20A, (delta & 0xFFFF) << 16, (p.x & 0xFFFF) | ((p.y & 0xFFFF) << 16))


def verify(exe, snapshot):
    proc = subprocess.Popen([str(exe)], cwd=ROOT)
    dc = None
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("Atlas | Rune"), timeout=25)
        dpi, area = user.GetDpiForWindow(hwnd), rect(hwnd)
        print("Client", area, "DPI", dpi)

        if (area, dpi) != ((1200, 800), 96):
            raise RuntimeError("Use the benchmark geometry and a 96 DPI desktop")
        # Keep only the disposable reference window visible for image sampling.
        if not user.SetWindowPos(hwnd, -1, 40, 40, 0, 0, 0x01 | 0x10 | 0x40):
            raise c.WinError(c.get_last_error())
        origin = w.POINT()
        if not user.ClientToScreen(hwnd, c.byref(origin)):
            raise c.WinError(c.get_last_error())
        # Sample the composed desktop. The window DC may retain an old CPU frame.
        dc = user.GetDC(None)
        if not dc:
            raise c.WinError(c.get_last_error())

        def pixel(x, y):
            return gdi.GetPixel(dc, origin.x + x, origin.y + y)

        def button():
            return pixel(1059, 36)

        def samples(dy=0):
            return [pixel(x, y + dy) for x, y in [(96, 523), (612, 550), (972, 604)]]

        # Win32 COLORREF stores the red channel in the low byte.
        wait_for(proc, lambda: button() == 0x20241C)
        time.sleep(0.5)
        if snapshot:
            import capture
            capture.ROOT = exe.parent.parent
            capture.capture(proc, hwnd, "atlas-rune", origin=origin)
        before = samples()
        if len(set(before)) != 3 or before == samples(-96):
            raise RuntimeError(f"Unexpected image samples {before!r}")
        for color in [0x6AF8D6, 0x20241C]:
            post(hwnd, 0x200, 0, 1102 | (36 << 16))
            click(hwnd, 1102, 36)
            wait_for(proc, lambda: button() == color)
            print(f"Save click COLORREF {button():06x}")
        wheel(hwnd, -120)
        wait_for(proc, lambda: samples(-96) == before)
        if button() != 0x20241C:
            raise RuntimeError("Header moved after scrolling")
        wheel(hwnd, 120)
        wait_for(proc, lambda: samples() == before)
        print("Three tile pixels moved up 96px and returned")
        post(hwnd, 0x10)
        if proc.wait(timeout=8) != 0:
            raise RuntimeError(f"Rune exited with {proc.returncode}")
    except Exception:
        if proc.poll() is None and dc:
            print(f"At failure, button COLORREF {button():06x}, tile samples {samples()}")
        raise
    finally:
        if dc:
            user.ReleaseDC(None, dc)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=8)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=DEFAULT)
    parser.add_argument("--snapshot", action="store_true", help="Write target/release/build/atlas-rune.png")
    args = parser.parse_args()
    verify(args.exe.resolve(), args.snapshot)
