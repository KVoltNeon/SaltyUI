"""Black-box native tests. Uses only the Python standard library on Windows."""
import argparse
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import time
import os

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
user.ClientToScreen.argtypes = [w.HWND, c.POINTER(w.POINT)]
user.GetPropW.argtypes = [w.HWND, w.LPCWSTR]
user.GetPropW.restype = w.HANDLE
user.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
user.IsWindowVisible.argtypes = [w.HWND]
user.MoveWindow.argtypes = [w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.BOOL]
user.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
enum_handler = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "build"

def windows(pid):
    result = {}
    @enum_handler
    def match(hwnd, _):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, c.byref(owner))
        if owner.value == pid and user.IsWindowVisible(hwnd):
            title = c.create_unicode_buffer(512)
            user.GetWindowTextW(hwnd, title, len(title))
            # Windows can create an untitled input indicator on a private
            # desktop. Keep counting untitled application windows.
            if not title.value:
                kind = c.create_unicode_buffer(128)
                user.GetClassNameW(hwnd, kind, len(kind))
                if kind.value in ("UAC Input Indicator", "UAC_InputIndicatorOverlayWnd"):
                    return True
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


def visible_pixel(hwnd, x, y):
    pt = w.POINT(x, y)
    if not user.ClientToScreen(hwnd, c.byref(pt)):
        raise c.WinError(c.get_last_error())
    return pixel(None, pt.x, pt.y)

def click(hwnd, x, y):
    param = x | (y << 16)
    post(hwnd, 0x201, 1, param)
    post(hwnd, 0x202, 0, param)


def reduced_motion():
    enabled = w.BOOL(True)
    # Match sui_reduced_motion. Never change the host preference.
    return bool(user.SystemParametersInfoW(0x1042, 0, c.byref(enabled), 0) and not enabled.value)


def place_client(proc, hwnd):
    # CW_USEDEFAULT can cascade a new client outside the desktop after
    # many launches. Preserve the client size and do not activate it.
    wait_for(proc, lambda: user.GetPropW(hwnd, "SaltyUI.Render.Direct2D.v1"))
    user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]
    if not user.SetWindowPos(hwnd, w.HWND(-1), 38, 38, 0, 0, 0x51):
        raise c.WinError(c.get_last_error())

def hello(proc, hwnd):
    # A visible HWND can precede both the first paint and the final client
    # size. Match the composited pixel, as in the target recovery test.
    scale = user.GetDpiForWindow(hwnd) / 96
    def expect(color):
        def sample():
            w, h = rect(hwnd)
            return visible_pixel(hwnd, w // 2 - round(10*scale), h // 2 + round(17*scale))
        try:
            wait_for(proc, lambda: sample() == color)
        except TimeoutError as err:
            raise RuntimeError(f"Lights at {rect(hwnd)} expected {color:#x}, saw {sample():#x}") from err
    expect(0xffffff)
    width, height = rect(hwnd)
    click(hwnd, width//2, height//2 + round(17*scale))
    expect(0x88ad21)
    post(hwnd, 0x100, 32)
    post(hwnd, 0x101, 32)
    expect(0xffffff)
    assert user.MoveWindow(hwnd, 60, 60, 612, 420, True)
    wait_for(proc, lambda: rect(hwnd)[0] != width)
    expect(0xffffff)
    print(f"Switch pointer, keyboard, resize at {scale:.2f}x passed")

def send_key(hwnd, key):
    post(hwnd, 0x100, key)
    post(hwnd, 0x101, key)

def editor(proc, hwnd):
    s = user.GetDpiForWindow(hwnd) / 96
    # The active line fill moves after Enter. Supplementary characters
    # arrive as a UTF-16 pair on Windows.
    def active(row):
        return visible_pixel(hwnd, int(60*s), int((92+28*row)*s)) == 0xfff5f0
    wait_for(proc, lambda: active(0))
    for unit in (0x754c, 0xd83e, 0xdd8a, 0x61, 0x301):
        post(hwnd, 0x102, unit)
    send_key(hwnd, 13)
    wait_for(proc, lambda: active(1))
    send_key(hwnd, 8)
    wait_for(proc, lambda: active(0))
    click(hwnd, int(102*s), int(149*s))
    wait_for(proc, lambda: active(2))
    # First close warns about modified content. The test buffer is unsaved.
    post(hwnd, 0x10)
    time.sleep(.2)
    assert proc.poll() is None
    print("Unicode, editor caret movement, text hit and close warning passed")

def data(proc, hwnd):
    s = user.GetDpiForWindow(hwnd) / 96
    def selected(y):
        return visible_pixel(hwnd, int(20*s), int(y*s)) == 0xffe4d4
    wait_for(proc, lambda: selected(122))
    post(hwnd, 0x20a, (0x10000 - 120) << 16)
    wait_for(proc, lambda: not selected(122))
    send_key(hwnd, 35)
    wait_for(proc, lambda: selected(582))
    send_key(hwnd, 36)
    wait_for(proc, lambda: selected(122))
    click(hwnd, int(50*s), int(158*s))
    wait_for(proc, lambda: selected(158))
    rounds = int(os.environ.get("SALTY_STRESS", "0"))
    if rounds:
        for _ in range(rounds):
            send_key(hwnd, 35)
            wait_for(proc, lambda: selected(582))
            send_key(hwnd, 36)
            wait_for(proc, lambda: selected(122))
        print(f"Repeated {rounds} trips across 1,000,000 rows")
    print("Virtualized scrolling, End, Home and selection passed")

def place_workspace_window(hwnd, x, width, height):
    # Another app can cover the first HWND as the next inspector opens.
    # Keep only these short-lived test windows above it without taking focus.
    user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]
    if not user.SetWindowPos(hwnd, w.HWND(-1), x, 152, width, height, 0x0010):
        raise c.WinError(c.get_last_error())


SELECTED_TAB = 0xebe9e8  # Light theme selection pill in Windows COLORREF order.


def workspace(proc, hwnd):
    other = wait_for(proc, lambda: windows(proc.pid).get("SaltyUI Inspector"))
    s = user.GetDpiForWindow(hwnd) / 96
    place_client(proc, other)
    # Wait for the initial paint before resizing both windows. Startup may
    # still be inside ShowWindow on the second HWND.
    def inspector_ready(window):
        return visible_pixel(window, int(35*s), int(260*s)) in (0x1f1c1a, 0x383331)
    wait_for(proc, lambda: inspector_ready(other))
    place_workspace_window(hwnd, 130, int(600*s), int(460*s))
    place_workspace_window(other, 130 + int(620*s), int(370*s), int(365*s))
    post(hwnd, 0x2a3)
    def selected(index):
        # Sample the bottom of the moving pill, clear of the label.
        x = 26*s + (rect(hwnd)[0] - 52*s) * (index + .5) / 3
        return visible_pixel(hwnd, round(x), round(122*s)) == SELECTED_TAB
    wait_for(proc, lambda: selected(0))
    click(other, int(60*s), int(265*s))
    wait_for(proc, lambda: selected(1) and not selected(0))
    def spawn(n):
        width = rect(hwnd)[0]
        click(hwnd, width - round(75*s), round(45*s))
        added = wait_for(proc, lambda: windows(proc.pid).get(f"SaltyUI Inspector {n}"))
        # A visible HWND may still be inside ShowWindow. Confirm the new
        # client's own first paint before resizing, away from the first inspector.
        place_client(proc, added)
        wait_for(proc, lambda: inspector_ready(added))
        place_workspace_window(added, 130 + int(620*s), int(370*s), int(365*s))
        wait_for(proc, lambda: inspector_ready(added))
        return added
    for index in range(2, 6):
        instance = spawn(index)
        post(instance, 0x10)
        wait_for(proc, lambda: len(windows(proc.pid)) == 2)
    added = spawn(6)
    post(other, 0x10)
    wait_for(proc, lambda: other not in windows(proc.pid).values())
    place_workspace_window(added, 130 + int(620*s), int(370*s), int(365*s))
    click(added, int(60*s), int(265*s))
    wait_for(proc, lambda: selected(2) and not selected(1))
    post(hwnd, 0x10)
    wait_for(proc, lambda: len(windows(proc.pid)) == 1)
    assert added in windows(proc.pid).values()
    # The final dynamic window retains live input after both initial windows close.
    # The switch sits at the trailing edge of the labeled row.
    x = rect(added)[0] - round(39*s)
    y = round(130*s)
    before = visible_pixel(added, x, y)
    click(added, x, y)
    wait_for(proc, lambda: visible_pixel(added, x, y) != before)
    print("Cross-window update, dynamic creation and independent close passed")

def gallery(proc, hwnd):
    s = user.GetDpiForWindow(hwnd) / 96
    def at(x, y):
        return visible_pixel(hwnd, round(x*s), round(y*s))
    def press(x, y):
        click(hwnd, round(x*s), round(y*s))
    def near(color, expected):
        return all(abs((color >> shift & 255) - (expected >> shift & 255)) <= 2
                   for shift in (0, 8, 16))
    reference = None
    since = 0.0
    def ready():
        nonlocal reference, since
        # The startup spring passes through the color tolerance before
        # settling. Require a steady center and highlight before taking
        # the reference. Both endpoint comparisons below stay exact.
        if at(42, 151) == 0xffffff and at(600, 353) == 0xf4f1f0:
            center = at(536, 351)
            highlight = at(531, 345)
            if near(center, 0xea9758) and near(highlight, 0xfef5b1):
                if reference != (center, highlight):
                    reference, since = (center, highlight), time.monotonic()
                if time.monotonic() - since >= 0.15:
                    return center
                return None
        reference = None
    try:
        left = wait_for(proc, ready)
    except TimeoutError as err:
        raise RuntimeError(f"Gallery at {rect(hwnd)} saw canvas {at(42,151):#x}, track {at(600,353):#x}, "
                           f"orb {at(536,351):#x}, highlight {at(531,345):#x}") from err
    press(590, 552)
    try:
        wait_for(proc, lambda: at(854, 351) == left)
    except TimeoutError as err:
        raise RuntimeError(f"Gallery at {rect(hwnd)} expected right orb {left:#x}, "
                           f"saw left {at(536,351):#x}, right {at(854,351):#x}") from err
    press(60, 300)
    wait_for(proc, lambda: at(42, 151) == 0x201d1c)
    press(846, 550)
    # Reset belongs to the spring card. Only the switch restores light mode.
    wait_for(proc, lambda: at(42, 151) == 0x201d1c and at(536, 351) == left)
    press(60, 300)
    wait_for(proc, lambda: at(42, 151) == 0xffffff and at(536, 351) == left)
    press(183, 179)
    # Leave the tab before comparing its resting tint. A hovered selection
    # uses a different opacity, including while its position is animating.
    post(hwnd, 0x2a3)
    wait_for(proc, lambda: at(192, 195) == SELECTED_TAB)
    send_key(hwnd, 37)
    wait_for(proc, lambda: at(86, 195) == SELECTED_TAB and at(192, 195) != SELECTED_TAB)
    print("Keyed controls, spring, theme switch, reset and tab reversal passed")

def exercise(name, title, check):
    proc = subprocess.Popen([str(BIN / (name + ".exe"))])
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get(title))
        place_client(proc, hwnd)
        check(proc, hwnd)
        for h in windows(proc.pid).values():
            post(h, 0x10)
        assert proc.wait(8) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui", action="store_true", help="Check the GUI subsystem copies in build/gui")
    if parser.parse_args().gui:
        BIN = BIN / "gui"
    exercise("hello", "SaltyUI Lights", hello)
    exercise("editor", "SaltyUI Editor", editor)
    exercise("data", "SaltyUI Data", data)
    exercise("workspace", "SaltyUI Workspace", workspace)
    exercise("gallery", "SaltyUI Gallery", gallery)
