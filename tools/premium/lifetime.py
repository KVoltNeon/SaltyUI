"""Exercise early close, resize and a successful renderer handoff on Windows."""
import ctypes as c
from ctypes import wintypes as w
import os
import subprocess

from compare import ROOT, checked, place, post, rect, user, windows
from windows_smoke import pixel, wait_for


def one(early):
    env = dict(os.environ, ATLAS_REDUCED="1")
    env.pop("SALTY_D2D",None)
    proc = subprocess.Popen([str(ROOT/"build/gui/atlas.exe")], cwd=ROOT, env=env)
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("Atlas | SaltyUI"))
        place(hwnd)
        pending = "SaltyUI.Render.Pending"
        done = "SaltyUI.Render.Upgraded"
        wait_for(proc,lambda:user.GetPropW(hwnd,pending) or user.GetPropW(hwnd,done))
        if not early:
            bounds = w.RECT()
            checked(user.GetWindowRect(hwnd, c.byref(bounds)))
            checked(user.SetWindowPos(hwnd,-1,0,0,bounds.right-bounds.left-80,
                                      bounds.bottom-bounds.top,0x2 | 0x10))
            wait_for(proc,lambda:rect(hwnd)==(1120,800) and user.GetPropW(hwnd,done))
            wait_for(proc,lambda:pixel(hwnd,979,36)==0x20241c)
        state = "pending" if user.GetPropW(hwnd,pending) else "upgraded"
        post(hwnd,0x10)
        if proc.wait(5) or hwnd in windows(proc.pid).values():
            raise RuntimeError("Window did not exit cleanly")
        return state
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(5)


if __name__ == "__main__":
    for early in [True,False]:
        states = [one(early) for _ in range(6)]
        print("Close at first observed target" if early else "Resize then close", states)
