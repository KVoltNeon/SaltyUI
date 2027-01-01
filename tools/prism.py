"""Exercise the actual Prism client. Optionally save native captures under build/."""
import argparse
import ctypes as c
from ctypes import wintypes as w
import time

import windows_smoke as smoke
from windows_smoke import click, pixel, post, rect, send_key, user, wait_for


def check(proc, hwnd, capture=False):
    from capture import capture as save
    if user.GetDpiForWindow(hwnd) != 96 or rect(hwnd) != (1180, 760):
        raise RuntimeError("Prism requires an unobstructed 1180x760 client at 96 DPI")
    user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]
    if not user.SetWindowPos(hwnd, -1, 30, 30, 0, 0, 0x51):
        raise c.WinError(c.get_last_error())

    def sample(x, y):
        return pixel(hwnd, x, y)

    def wait(x, y, color):
        wait_for(proc, lambda: sample(x, y) == color)

    def snap(name):
        if capture:
            time.sleep(.12)
            save(proc, hwnd, "prism-" + name)

    lime = 0x87f8d0
    selected = 0x25352d
    reduced = smoke.reduced_motion()
    print("Prism system reduction", reduced, flush=True)
    wait(1068, 33, lime)
    wait(918, 140, selected)
    wait(129, 706, 0x453c3b if reduced else lime)
    click(hwnd, 1109, 33)  # Pause, or step one second with system reduction.
    if reduced:
        wait(129, 706, lime)
        wait(178, 706, 0x453c3b)
    click(hwnd, 95, 706)
    wait(150, 706, 0x453c3b)
    snap("knot")
    # Test the rendered geometry independent of text and the control panel.
    def signature():
        return [sample(x, y) for x in range(245, 621, 40) for y in range(172, 590, 45)]

    before = signature()
    if len(set(before)) < 20:
        raise RuntimeError("Missing shaded wireframe")
    post(hwnd, 0x201, 1, 400 | (300 << 16))
    post(hwnd, 0x200, 1, 486 | (348 << 16))
    post(hwnd, 0x202, 0, 486 | (348 << 16))
    wait_for(proc, lambda: sum(a != b for a, b in zip(signature(), before)) > 25)
    click(hwnd, 980, 36)
    wait(123, 706, 0x453c3b if reduced else lime)
    click(hwnd, 1106, 34)
    click(hwnd, 432, 706)
    wait(392, 706, lime)
    wait(465, 706, 0x453c3b)
    time.sleep(.85)
    if sample(465, 706) != 0x453c3b:
        raise RuntimeError("Paused playhead advanced")
    click(hwnd, 1014, 158)
    wait(1013, 140, selected)
    click(hwnd, 975, 255)
    wait_for(proc, lambda: sample(981, 239) != 0x1b1717)
    snap("bloom")
    send_key(hwnd, 51)
    wait(1108, 140, selected)
    click(hwnd, 1123, 256)
    click(hwnd, 966, 362)
    wait(1020, 362, 0x453c3b)
    send_key(hwnd, 35)
    wait(1100, 362, lime)
    snap("wave")
    click(hwnd, 1137, 625)
    post(hwnd, 0x200, 0, 860 | (689 << 16))
    # Let the thumb settle on the left before sampling the unhovered rail.
    wait(1126, 624, 0xffffff)
    wait(1149, 624, 0x342d2c)
    click(hwnd, 1137, 668)
    post(hwnd, 0x200, 0, 860 | (689 << 16))
    wait(1123, 668, lime)
    click(hwnd, 1107, 36)  # Step one second while reduced.
    wait(470, 706, lime)
    time.sleep(.65)
    if sample(527, 706) != 0x453c3b:
        raise RuntimeError("Reduced-motion mode kept running")
    click(hwnd, 1136, 667)
    click(hwnd, 1108, 36)
    if reduced:
        # The system setting keeps Step active after the local switch is off.
        # Sample either side of the stationary thumb, clear of its shadow.
        wait(518, 706, lime)
        wait(544, 706, 0xffffff)
        wait(572, 706, 0x453c3b)
        time.sleep(.65)
        if sample(544, 706) != 0xffffff or sample(572, 706) != 0x453c3b:
            raise RuntimeError("System reduced motion did not hold the stepped playhead")
        click(hwnd, 1108, 36)
        wait(629, 706, 0x453c3b)
    wait(532, 706, lime)
    print("Prism rotation, forms, palette, playback, scrubbing, keyboard, glow and reduction passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    smoke.BIN = smoke.ROOT / "build/gui"
    smoke.exercise("prism", "Prism | SaltyUI", lambda proc, h: check(proc, h, args.capture))
