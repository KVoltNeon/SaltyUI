"""Exercise early close, resize, handoff resize bursts and multi-window adaptive teardown on Windows."""
import ctypes as c
from ctypes import wintypes as w
import os
import subprocess
import time

from compare import ROOT, checked, place, post, rect, user, windows
from windows_smoke import click, pixel, wait_for

PENDING = "SaltyUI.Render.Pending"
DONE = "SaltyUI.Render.Upgraded"


def one(early):
    env = dict(os.environ, ATLAS_REDUCED="1")
    env.pop("SALTY_D2D", None)
    proc = subprocess.Popen([str(ROOT / "build/gui/atlas.exe")], cwd=ROOT, env=env)
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("Atlas | SaltyUI"))
        place(hwnd)
        wait_for(proc, lambda: user.GetPropW(hwnd, PENDING) or user.GetPropW(hwnd, DONE))
        if not early:
            bounds = w.RECT()
            checked(user.GetWindowRect(hwnd, c.byref(bounds)))
            checked(user.SetWindowPos(hwnd, -1, 0, 0, bounds.right - bounds.left - 80,
                                      bounds.bottom - bounds.top, 0x2 | 0x10))
            wait_for(proc, lambda: rect(hwnd) == (1120, 800) and user.GetPropW(hwnd, DONE))
            wait_for(proc, lambda: pixel(hwnd, 979, 36) == 0x20241c)
        state = "pending" if user.GetPropW(hwnd, PENDING) else "upgraded"
        post(hwnd, 0x10)
        if proc.wait(5) or hwnd in windows(proc.pid).values():
            raise RuntimeError("Window did not exit cleanly")
        return state
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(5)


def resize_burst():
    env = dict(os.environ, ATLAS_REDUCED="1")
    env.pop("SALTY_D2D", None)
    proc = subprocess.Popen([str(ROOT / "build/gui/atlas.exe")], cwd=ROOT, env=env)
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("Atlas | SaltyUI"))
        place(hwnd)
        wait_for(proc, lambda: user.GetPropW(hwnd, PENDING) or user.GetPropW(hwnd, DONE))
        outer = w.RECT()
        checked(user.GetWindowRect(hwnd, c.byref(outer)))
        old_w, old_h = rect(hwnd)
        frame_w = (outer.right - outer.left) - old_w
        frame_h = (outer.bottom - outer.top) - old_h
        for width in (1080, 920, 760, 1040, 880, 1120):
            checked(user.SetWindowPos(hwnd, -1, 38, 38, width + frame_w, 800 + frame_h, 0x10 | 0x40))
            time.sleep(0.015)
        wait_for(proc, lambda: rect(hwnd) == (1120, 800) and user.GetPropW(hwnd, DONE))
        wait_for(proc, lambda: pixel(hwnd, 979, 36) == 0x20241c)
        post(hwnd, 0x10)
        if proc.wait(5) or hwnd in windows(proc.pid).values():
            raise RuntimeError("Resize burst window did not exit cleanly")
        return "upgraded"
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(5)


def multi_window_adaptive(cycles=8):
    exe = None
    for candidate in (ROOT / "build/gui/workspace.exe", ROOT / "build/workspace.exe"):
        if candidate.is_file():
            exe = candidate
            break
    if exe is None:
        raise RuntimeError("Workspace executable not found for multi-window adaptive lifetime check")
    env = dict(os.environ, SALTY_D2D="adaptive")
    proc = subprocess.Popen([str(exe)], cwd=ROOT, env=env)
    try:
        main_hwnd = wait_for(proc, lambda: windows(proc.pid).get("SaltyUI Workspace"))
        first_inspector = wait_for(proc, lambda: windows(proc.pid).get("SaltyUI Inspector"))
        scale = user.GetDpiForWindow(main_hwnd) / 96
        checked(user.SetWindowPos(main_hwnd, -1, 60, 60, 0, 0, 0x1 | 0x10 | 0x40))
        wait_for(proc, lambda: user.GetPropW(main_hwnd, DONE))
        wait_for(proc, lambda: user.GetPropW(first_inspector, DONE))
        states = []
        for idx in range(2, 2 + cycles):
            width = rect(main_hwnd)[0]
            click(main_hwnd, width - round(75 * scale), round(45 * scale))
            child = wait_for(proc, lambda i=idx: windows(proc.pid).get(f"SaltyUI Inspector {i}"))
            wait_for(proc, lambda h=child: user.GetPropW(h, PENDING) or user.GetPropW(h, DONE))
            states.append("pending" if user.GetPropW(child, PENDING) else "upgraded")
            post(child, 0x10)
            wait_for(proc, lambda: len(windows(proc.pid)) == 2)
        assert user.GetPropW(main_hwnd, DONE)
        for h in list(windows(proc.pid).values()):
            post(h, 0x10)
        if proc.wait(6) or windows(proc.pid):
            raise RuntimeError("Multi-window adaptive process did not exit cleanly")
        return states
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(5)


if __name__ == "__main__":
    for early in [True, False]:
        states = [one(early) for _ in range(6)]
        print("Close at first observed target" if early else "Resize then close", states)
    burst_states = [resize_burst() for _ in range(3)]
    print("Resize burst during handoff", burst_states)
    mw_states = multi_window_adaptive(8)
    print("In-process multi-window adaptive open/close", mw_states)
