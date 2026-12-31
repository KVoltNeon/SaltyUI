"""Exercise a normal six-photo Atlas window on a visible Windows 96 DPI desktop."""

import ctypes as c
from ctypes import wintypes as w
import os
import subprocess
import time

from compare import INK, LIME, PAPER, ROOT, checked, gdi, place, rgb, user, windows
from windows_smoke import click, post, rect, send_key, wait_for

user.SendMessageTimeoutW.argtypes = [
    w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, c.POINTER(c.c_size_t)
]
user.SendMessageTimeoutW.restype = w.LPARAM


def point(x, y):
    return (x & 65535) | ((y & 65535) << 16)


PICKER_SURFACE = (240, 241, 244)  # WidgetTheme.light().subtle


def run():
    env = os.environ.copy()
    env.pop("ATLAS_REDUCED", None)
    env.pop("SALTY_D2D", None)
    proc = subprocess.Popen([str(ROOT / "build/gui/atlas.exe")], cwd=ROOT, env=env)
    dc = None
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("Atlas | SaltyUI"))
        origin = place(hwnd)
        dc = checked(user.GetDC(None))

        def at(x, y):
            return rgb(dc, origin, x, y)

        def warm(x, y):
            r, _, b = at(x, y)
            return r > b + 25

        def cool(x, y):
            r, _, b = at(x, y)
            return b > r + 12

        def check(name, test):
            try:
                wait_for(proc, test, timeout=3)
            except TimeoutError as err:
                raise RuntimeError(f"Atlas failed {name} at {rect(hwnd)}") from err
            print("PASS", name, flush=True)

        def press(x, y):
            click(hwnd, x, y)
            # Park synthetic hover in the margin, away from the photo overlays.
            post(hwnd, 0x200, 0, point(10, 415))

        def resize(width):
            outer = w.RECT()
            checked(user.GetWindowRect(hwnd, c.byref(outer)))
            old_w, old_h = rect(hwnd)
            checked(user.SetWindowPos(hwnd, -1, 38, 38, width + outer.right - outer.left - old_w,
                                      800 + outer.bottom - outer.top - old_h, 0x10 | 0x40))
            wait_for(proc, lambda: rect(hwnd) == (width, 800))
            origin.x = origin.y = 0
            checked(user.ClientToScreen(hwnd, c.byref(origin)))

        check("three-column gallery", lambda: at(966, 36) == INK and warm(850, 194)
              and cool(231, 584) and warm(580, 656) and cool(897, 580))
        for x, y, expected in [(600, 36, 2), (365, 36, 1), (872, 36, 1), (1000, 36, 1), (1174, 36, 1), (600, 90, 1)]:
            hit = c.c_size_t()
            checked(user.SendMessageTimeoutW(hwnd, 0x84, 0, point(origin.x + x, origin.y + y),
                                             2, 1000, c.byref(hit)))
            if hit.value != expected:
                raise RuntimeError(f"WM_NCHITTEST at {(x, y)} returned {hit.value}, expected {expected}")
        print("PASS caption drag area and client controls")
        press(920, 36)
        check("dark mode", lambda: at(10, 35) == (20,24,23) and at(20, 470) == (20,24,23))
        press(920, 36)
        check("light mode", lambda: at(10, 35) == PAPER and at(20, 470) == PAPER)
        # Compare against the uncovered, settled photo, never a frame from
        # the middle of a viewer exit. The two renderers can round differently.
        wait_for(proc, lambda: not user.GetPropW(hwnd, "SaltyUI.Render.Pending"))
        time.sleep(.12)
        reference = at(580, 656)
        second_row = at(490, 792)
        press(872, 36)
        check("photo picker", lambda: at(568, 162) == PICKER_SURFACE)
        for ch in "morocco":
            post(hwnd, 0x102, ord(ch))
        time.sleep(.22)
        send_key(hwnd, 13)
        check("search by location opens Monolith", lambda: warm(306, 320) and at(10, 400)[0] < 90)
        send_key(hwnd, 27)
        check("dismiss picked photo", lambda: at(10, 400) == PAPER and at(580, 656) == reference)
        press(1102, 435)
        check("sort opened for keyboard", lambda: at(989, 484) == PICKER_SURFACE)
        time.sleep(0.25)
        # Check both rows inside the compact menu, away from the labels.
        first = at(1141, 480)
        second = at(1141, 504)
        if first == second:
            raise RuntimeError("Missing initial sort highlight")
        send_key(hwnd, 40)
        time.sleep(0.25)
        moved = at(580, 656) != reference or (at(1141, 480), at(1141, 504)) != (second, first)
        send_key(hwnd, 27)
        send_key(hwnd, 36)
        check("Home after Escape", lambda: at(580, 656) == reference)
        time.sleep(0.2)
        press(1102, 435)
        check("sort opened for outside click", lambda: at(989, 484) == PICKER_SURFACE)
        press(367, 509)
        time.sleep(0.25)
        saved = at(354, 509) == LIME
        if moved or saved:
            raise RuntimeError(f"Atlas sort Down failed: {moved}, outside press saved: {saved}")
        print("PASS sort Down highlights without scrolling, outside click dismisses only")
        press(367, 509)
        check("second press saves", lambda: at(354, 509) == LIME)
        press(367, 509)
        check("restore first heart", lambda: at(354, 509) != LIME)
        press(1102, 435)
        check("reopen for keyboard commit", lambda: at(989, 484) == PICKER_SURFACE)
        send_key(hwnd, 40)
        send_key(hwnd, 13)
        def settled_sort(name, color):
            # A crossing thumbnail can match the destination hue before the
            # outgoing popup has finished painting. Wait one full transition.
            time.sleep(.25)
            check(name, lambda: color(605, 532) and at(989, 484) != PICKER_SURFACE)

        settled_sort("sort Enter commits", warm)
        press(1102, 435)
        check("reopen for keyboard restore", lambda: at(989, 484) == PICKER_SURFACE)
        send_key(hwnd, 38)
        send_key(hwnd, 13)
        settled_sort("restore via keyboard", cool)
        press(1102, 435)
        check("sort overlay", lambda: at(989, 484) == PICKER_SURFACE)
        press(1055, 504)
        settled_sort("reverse order", warm)
        press(1102, 435)
        check("reopen sort", lambda: at(989, 484) == PICKER_SURFACE)
        press(1055, 482)
        settled_sort("restore order", cool)
        press(1000, 36)
        check("save series", lambda: at(966, 36) == LIME)
        press(365, 36)
        check("saved collection", lambda: cool(231, 268) and warm(580, 340) and cool(897, 264))
        press(1000, 36)
        check("empty saved collection", lambda: at(966, 36) == INK and at(231, 268) == PAPER
              and at(580, 340) == PAPER and at(897, 264) == PAPER)
        press(260, 36)
        check("discover", lambda: warm(850, 194) and cool(231, 584))
        press(367, 509)
        check("save one photograph", lambda: at(354, 509) == LIME)
        press(365, 36)
        check("single saved photograph", lambda: cool(231, 268) and at(354, 193) == LIME
              and at(580, 340) == PAPER and at(897, 264) == PAPER)
        press(367, 193)
        check("remove saved photograph", lambda: at(231, 268) == PAPER and at(354, 193) == PAPER)
        press(260, 36)
        check("restore gallery", lambda: warm(850, 194) and cool(231, 584))
        press(1113, 337)
        check("next feature", lambda: cool(850, 194))
        press(231, 584)
        check("open preview", lambda: cool(306, 320) and at(10, 400)[0] < 90)
        send_key(hwnd, 39)
        check("next preview", lambda: warm(306, 320))
        send_key(hwnd, 37)
        check("previous preview", lambda: cool(306, 320))
        send_key(hwnd, 27)
        check("escape preview", lambda: at(10, 400) == PAPER and at(580, 656) == reference
              and at(490, 792) == second_row)
        # With two rows at a 304px stride, End moves 476 + 2*304 - 800 = 284px.
        # Use the same unoccupied margin as press(). A wheel over the arch
        # legitimately changes its hover shading as well as its position.
        post(hwnd, 0x20A, (65536 - 120) << 16, point(origin.x + 10, origin.y + 415))
        check("wheel 96 pixels", lambda: at(580, 560) == reference and at(580, 656) == PAPER)
        send_key(hwnd, 35)
        check("end of six photos", lambda: at(580, 372) == reference and at(490, 508) == second_row)
        send_key(hwnd, 36)
        check("home", lambda: at(580, 656) == reference)
        resize(820)
        check("two columns", lambda: at(410, 584) == PAPER and cool(231, 584) and warm(580, 656))
        resize(532)
        check("one column", lambda: cool(410, 584) and cool(231, 584))
        click(hwnd, 532 - 26, 36)
        if proc.wait(timeout=4):
            raise RuntimeError(f"Atlas exit code {proc.returncode}")
        print("PASS close button")
    finally:
        if dc:
            user.ReleaseDC(None, dc)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    run()
