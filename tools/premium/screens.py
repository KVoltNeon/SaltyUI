"""Capture only Atlas's three interactive client states on Windows at 96 DPI."""
import os
import subprocess
import time

from compare import ROOT, place, ready, user, windows
from capture import capture
from windows_smoke import click, pixel, post, wait_for


def main():
    env = os.environ.copy()
    for setting in ("SALTY_D2D", "ATLAS_REDUCED"):
        env.pop(setting, None)
    app = subprocess.Popen([str(ROOT/"build/gui/atlas.exe")],env=env,cwd=ROOT)
    try:
        hwnd = wait_for(app, lambda: windows(app.pid).get("Atlas | SaltyUI"))
        place(hwnd)
        # The normal demo places the save button left of the caption buttons.
        def read(x, y):
            c = pixel(hwnd, 966 if x == 1059 else x, y)
            return tuple((c >> shift) & 255 for shift in (0,8,16))
        wait_for(app, lambda: ready(read))
        time.sleep(.75)
        post(hwnd, 0x200, 0, 10 | (430 << 16))
        time.sleep(.1)
        capture(app, hwnd, "atlas")
        click(hwnd, 920, 36)
        post(hwnd, 0x200, 0, 10 | (430 << 16))
        wait_for(app, lambda: read(10, 35) == (20,24,23))
        capture(app, hwnd, "atlas-dark")
        click(hwnd, 580, 558)
        wait_for(app, lambda: read(10, 400)[0] < 17)
        time.sleep(.35)
        capture(app, hwnd, "atlas-detail")
        post(hwnd, 0x10)
        if app.wait(5):
            raise RuntimeError("Unexpected exit")
    finally:
        if app.poll() is None:
            app.terminate()
            app.wait(5)


if __name__ == "__main__":
    main()
