"""Read pixels and exercise image retention in a single temporary probe window."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from windows_smoke import pixel, post, send_key, user, wait_for, windows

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
        scale = user.GetDpiForWindow(hwnd) / 96

        def rgb(x, y):
            c = pixel(hwnd, round(x * scale), round(y * scale))
            return c & 255, (c >> 8) & 255, (c >> 16) & 255

        def check(x, y, expected, tolerance=0):
            actual = rgb(x, y)
            assert all(abs(a - b) <= tolerance for a, b in zip(actual, expected)), (
                (x, y), actual, expected, tolerance)

        def images():
            # Only the middle third of each 3:1 bitmap should be visible.
            for x in (18, 40, 62):
                check(x, 40, (0, 255, 0))
                check(x + 70, 40, (0, 255, 0), 12)
            for x in (11, 81, 151, 221):
                check(x, 11, (255, 255, 255))

        wait_for(proc, lambda: rgb(40, 130) == (102, 51, 153))
        images()
        check(250, 120, (0, 0, 0))
        check(110, 120, (255, 0, 255))
        check(155, 40, (230, 0, 25), 18)
        check(205, 40, (20, 0, 235), 18)
        check(250, 15, (230, 0, 25), 18)
        check(250, 65, (20, 0, 235), 18)
        assert rgb(180, 154)[0] < rgb(180, 162)[0] < rgb(180, 170)[0]
        # The decoder must release file handles. A second paint must use the cache.
        for name in ("論文.png", "photo.jpg"):
            (folder / name).rename(folder / (name + ".moved"))
        send_key(hwnd, 116)
        wait_for(proc, lambda: rgb(250, 120) == (0, 255, 255))
        images()
        post(hwnd, 0x10)
        assert proc.wait(timeout=8) == 0
        print(f"{target} paint, cover, cache replay, gradients, vectors, shadow and close passed at {scale:g}x")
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
