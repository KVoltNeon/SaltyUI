"""Read pixels and exercise image retention, eviction, stale reload and minimize safety."""
import argparse
import binascii
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from windows_smoke import pixel, place_client, post, send_key, user, wait_for, windows

user.ShowWindow.argtypes = [w.HWND, c.c_int]
user.ShowWindow.restype = w.BOOL
user.IsIconic.argtypes = [w.HWND]
user.IsIconic.restype = w.BOOL
user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]
user.SetWindowPos.restype = w.BOOL
user.InvalidateRect.argtypes = [w.HWND, c.c_void_p, w.BOOL]
user.InvalidateRect.restype = w.BOOL
user.SendMessageTimeoutW.argtypes = [
    w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, c.POINTER(c.c_size_t)
]
user.SendMessageTimeoutW.restype = w.LPARAM

FIXTURES = r"""
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$map = [System.Drawing.Bitmap]::new(90,30)
$g = [System.Drawing.Graphics]::FromImage($map)
try {
    $g.Clear([System.Drawing.Color]::Red)
    $g.FillRectangle([System.Drawing.Brushes]::Lime,30,0,30,30)
    $g.FillRectangle([System.Drawing.Brushes]::Blue,60,0,30,30)
    $g.Flush()
    $map.Save((Join-Path (Get-Location) '論文.png'), [System.Drawing.Imaging.ImageFormat]::Png)
    $map.Save((Join-Path (Get-Location) 'photo.jpg'), [System.Drawing.Imaging.ImageFormat]::Jpeg)
} finally {
    $g.Dispose()
    $map.Dispose()
}
"""


def probe(exe, folder, target):
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", FIXTURES],
                   cwd=folder, check=True, timeout=20)
    proc = subprocess.Popen([str(exe)], cwd=folder, env=dict(os.environ, SALTY_D2D=target))
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("SaltyUI paint probe"))
        place_client(proc, hwnd)
        scale = user.GetDpiForWindow(hwnd) / 96

        def rgb(x, y):
            c = pixel(hwnd, round(x * scale), round(y * scale))
            return c & 255, (c >> 8) & 255, (c >> 16) & 255

        def check(x, y, expected, tolerance=0):
            actual = rgb(x, y)
            assert all(abs(a - b) <= tolerance for a, b in zip(actual, expected)), (
                (x, y), actual, expected, tolerance)

        def images():
            check(176, 314, (255, 0, 0))
            check(164, 302, (255, 255, 255))
            check(208, 314, (0, 0, 255))
            check(236, 314, (34, 68, 204), 1)
            check(268, 314, (255, 127, 127), 1)
            # Only the middle third of each 3:1 bitmap should be visible.
            for x in (18, 40, 62):
                check(x, 40, (0, 255, 0))
                check(x + 70, 40, (0, 255, 0), 12)
            for x in (11, 81, 151, 221):
                check(x, 11, (255, 255, 255))

        def ramps():
            # The two middle green samples lie on the same diagonal isocolor line.
            check(11, 183, (255, 255, 255))
            check(17, 189, (255, 0, 0), 6)
            check(40, 212, (0, 255, 0), 14)
            check(25, 227, (0, 255, 0), 14)
            check(62, 234, (0, 0, 255), 6)
            # Equal color at half of each ellipse radius. Outside uses the final stop.
            check(81, 183, (255, 255, 255))
            check(110, 212, (255, 0, 0), 32)
            check(124, 212, (0, 255, 0), 20)
            check(110, 219, (0, 255, 0), 32)
            check(110, 232, (0, 0, 255), 6)
            # Offset focus and a centered gradient outline with an untouched middle.
            check(168, 212, (255, 0, 0), 32)
            check(186, 212, (0, 255, 0), 24)
            check(218, 212, (255, 0, 0), 6)
            check(250, 182, (0, 255, 0), 12)
            check(281, 212, (0, 0, 255), 6)
            check(250, 212, (255, 255, 255))
            # Gradient polygon with an even-odd hole, and an open gradient stroke.
            check(16, 270, (255, 255, 255))
            check(60, 300, (255, 255, 255))
            check(60, 281, (0, 255, 0), 14)
            check(26, 310, (255, 0, 0), 6)
            check(96, 310, (0, 0, 255), 6)
            check(196, 290, (255, 0, 0), 24)
            check(226, 290, (0, 255, 0), 24)
            check(260, 290, (0, 0, 255), 6)
            check(226, 296, (255, 255, 255))

        def check_private_digit(replay=False):
            if (folder / "InterVariable.ttf").exists() or (folder / "Inter.ttc").exists():
                # The 13 px digit gains its top row without moving the baseline.
                assert scale == 1, "The private font pixel probe requires a 96 DPI desktop"
                rows = [y for y in range(30, 50) if any(rgb(x, y)[0] < 200 for x in range(294, 303))]
                assert rows == list(range(34, 45)), rows
                # The same cached layout moves from a quarter to three quarters.
                # Sample the stem's two edges, including the integer pen above.
                for y, expected in [(40, (26, 227)), (64, (193, 53) if replay else (75, 171))]:
                    reds = tuple(rgb(x, y)[0] for x in (297, 298))
                    assert all(abs(a - b) <= 2 for a, b in zip(reds, expected)), (y, reds)
                # A clear gap below the dot and ink at both ends of the slash.
                dot = tuple(rgb(307, y)[0] for y in (34, 35, 37))
                assert dot[0] < 80 and dot[1] == 255 and dot[2] < 40, dot
                ends = (rgb(309, 58)[0], rgb(306, 70)[0])
                assert 120 <= ends[0] <= 140 and 145 <= ends[1] <= 165, ends
                if (folder / "Inter.ttc").exists():
                    assert dot == (64, 255, 26) and ends == (129, 158), (dot, ends)
                # A second run must fall back with the entire layout intact.
                for top in (122, 142):
                    assert any(rgb(x, y)[0] < 128 for y in range(top, top + 20) for x in range(294, 303))

        wait_for(proc, lambda: rgb(40, 130) == (102, 51, 153))
        check_private_digit()
        if scale == 1:
            # Translucent rounded fill and a one-pixel tree guide at 45/64 px.
            for x, y in ((302, 90), (296, 186)):
                check(x, y, (250, 250, 251))
                check(x, y + 12, (238, 239, 239))
                check(x, y + 24, (243, 243, 243))
        images()
        ramps()
        check(250, 120, (0, 0, 0))
        check(110, 120, (255, 0, 255))
        check(155, 40, (230, 0, 25), 18)
        check(205, 40, (20, 0, 235), 18)
        check(250, 15, (230, 0, 25), 18)
        check(250, 65, (20, 0, 235), 18)
        assert rgb(180, 154)[0] < rgb(180, 162)[0] < rgb(180, 170)[0]
        check(525, 123, (32, 62, 70))
        check(525, 165, (20, 30, 43))
        # The decoder must release file handles. A second paint must use the cache.
        for name in ("論文.png", "photo.jpg"):
            (folder / name).rename(folder / (name + ".moved"))
        send_key(hwnd, 116)
        wait_for(proc, lambda: rgb(250, 120) == (0, 255, 255))
        check_private_digit(replay=True)
        if scale == 1:
            for x, y in ((302, 90), (296, 186)):
                check(x, y, (248, 248, 248))
                check(x, y + 24, (246, 246, 246))
        check(525, 123, (20, 30, 43))
        check(525, 165, (32, 62, 70))
        images()
        ramps()
        post(hwnd, 0x10)
        assert proc.wait(timeout=8) == 0
        print(f"{target} paint, cover, cache replay, gradients, vectors, shadow and close passed at {scale:g}x")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def _png_chunk(tag, payload):
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", binascii.crc32(tag + payload))


def write_solid_png(path, width, height, rgb):
    row = b"\0" + bytes(rgb) * width
    raw = row * height
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", zlib.compress(raw, 1)) + _png_chunk(b"IEND", b"")
    path.write_bytes(data)


def small_color(index):
    return (20 + (index * 5) % 200, 40 + (index * 17) % 180, 60 + (index * 29) % 160)


BIG_COLORS = [
    (220, 40, 40), (40, 200, 40), (40, 80, 220), (220, 200, 40),
    (40, 200, 200), (200, 100, 40), (140, 60, 220), (80, 180, 120),
]
TICK_COLORS = [(16, 32, 48), (32, 192, 64), (208, 128, 16), (128, 32, 208)]


def probe_cache(exe, folder, target):
    write_solid_png(folder / "mutable.png", 64, 64, (0, 255, 0))
    tiles = folder / "tiles"
    tiles.mkdir()
    write_solid_png(tiles / "first.png", 64, 64, (0, 255, 0))
    for i in range(48):
        write_solid_png(folder / f"small_{i}.png", 128, 128, small_color(i))
    for i, color in enumerate(BIG_COLORS):
        write_solid_png(folder / f"big_{i}.png", 2048, 2048, color)

    proc = subprocess.Popen([str(exe)], cwd=folder, env=dict(os.environ, SALTY_D2D=target))
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("SaltyUI cache probe"))
        user.SetWindowPos(hwnd, w.HWND(-1), 60, 60, 0, 0, 0x0001 | 0x0010 | 0x0040)
        scale = user.GetDpiForWindow(hwnd) / 96

        def rgb(x, y):
            val = pixel(hwnd, round(x * scale), round(y * scale))
            return val & 255, (val >> 8) & 255, (val >> 16) & 255

        def check(x, y, expected):
            actual = rgb(x, y)
            assert actual == expected, ((x, y), actual, expected)

        tick = 0

        def wait_tick(expected):
            wait_for(proc, lambda: rgb(306, 14) == TICK_COLORS[expected % 4], timeout=12)

        def step(vk):
            nonlocal tick
            tick += 1
            # This no-activate window can be blurred. Use the same redraw
            # commands as the minimize test without taking keyboard focus.
            post(hwnd, 0x0111, vk)
            wait_tick(tick)

        # 1. Stale overwrite reload + Option A retention when file disappears.
        wait_tick(0)
        check(525, 123, (32, 62, 70))
        check(50, 50, (0, 255, 0))
        mutable = folder / "mutable.png"
        before_stat = mutable.stat()
        write_solid_png(mutable, 72, 72, (255, 0, 0))
        os.utime(mutable, (before_stat.st_atime + 2.0, before_stat.st_mtime + 2.0))
        step(116)
        check(50, 50, (255, 0, 0))
        mutable.rename(folder / "mutable.png.gone")
        step(116)
        check(50, 50, (255, 0, 0))

        # A directory watcher follows the old object when a package replaces
        # its asset directory. Both the replacement and a later edit must show.
        check(150, 50, (0, 255, 0))
        tiles.rename(folder / "old-tiles")
        tiles.mkdir()
        write_solid_png(tiles / "first.png", 99, 99, (255, 0, 0))
        step(116)
        check(150, 50, (255, 0, 0))
        write_solid_png(tiles / "first.png", 112, 112, (0, 0, 255))
        step(116)
        check(150, 50, (0, 0, 255))

        # 2. >32 unique images under 96 MiB (48 x 128x128 = 3 MiB) stay cached without thrashing.
        step(117)
        check(525, 165, (32, 62, 70))
        for i in (0, 15, 31, 32, 47):
            check(26 + (i % 8) * 32, 26 + (i // 8) * 32, small_color(i))
        for i in range(48):
            (folder / f"small_{i}.png").rename(folder / f"small_{i}.png.moved")
        step(116)
        for i in range(48):
            check(26 + (i % 8) * 32, 26 + (i // 8) * 32, small_color(i))

        # 3. >96 MiB unique image cycling (8 x 2048x2048 = 128 MiB decoded, 3 cycles = 384 MiB).
        quads = [(70, 58), (190, 58), (70, 154), (190, 154)]
        for _ in range(3):
            step(118)
            check(525, 207, (32, 62, 70))
            for idx, (x, y) in enumerate(quads):
                check(x, y, BIG_COLORS[idx])
            step(119)
            check(525, 249, (32, 62, 70))
            for idx, (x, y) in enumerate(quads):
                check(x, y, BIG_COLORS[4 + idx])

        # 4. WM_FONTCHANGE / WM_SETTINGCHANGE text-cache invalidation survival.
        post(hwnd, 0x001D, 0, 0)
        res = c.c_size_t()
        if not user.SendMessageTimeoutW(hwnd, 0x001A, 0, 0, 0x0002, 2000, c.byref(res)):
            raise c.WinError(c.get_last_error())
        step(116)
        for idx, (x, y) in enumerate(quads):
            check(x, y, BIG_COLORS[4 + idx])

        # No file remains to disguise a cache miss. Six 16 MiB bitmaps must
        # remain resident, with the two least recently used slots evicted.
        for i in range(8):
            (folder / f"big_{i}.png").rename(folder / f"big_{i}.gone")
        step(118)
        for idx, (x, y) in enumerate(quads):
            check(x, y, (255, 0, 255) if idx < 2 else BIG_COLORS[idx])
        step(119)
        for idx, (x, y) in enumerate(quads):
            check(x, y, BIG_COLORS[4 + idx])

        # 5. Minimize with queued redraws + restore must not abort with exit code 3.
        # WM_COMMAND reaches the probe even after minimize takes focus.
        post(hwnd, 0x0111, 116)
        post(hwnd, 0x0112, 0xF020, 0)
        wait_for(proc, lambda: bool(user.IsIconic(hwnd)), timeout=8)
        for _ in range(3):
            post(hwnd, 0x0111, 116)
            user.InvalidateRect(hwnd, None, False)
        time.sleep(0.15)
        assert proc.poll() is None, f"Minimized window exited unexpectedly with {proc.returncode}"
        user.ShowWindow(hwnd, 9)
        wait_for(proc, lambda: not user.IsIconic(hwnd), timeout=8)
        user.SetWindowPos(hwnd, w.HWND(-1), 60, 60, 0, 0, 0x0001 | 0x0010 | 0x0040)
        tick += 4
        wait_tick(tick)
        step(116)
        for idx, (x, y) in enumerate(quads):
            check(x, y, BIG_COLORS[4 + idx])

        post(hwnd, 0x10)
        assert proc.wait(timeout=8) == 0
        print(f"{target} overwrite, directory replacement, 48-image cache, exact 96 MiB LRU, font invalidation and minimize/restore passed")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", type=Path, default=ROOT / "build" / "paint_probe.exe")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="salty-paint-") as work:
        probe(args.exe.resolve(strict=True), Path(work), os.environ.get("SALTY_D2D", "default"))
