"""Exercise an interrupted Direct2D upgrade in a temporary instrumented build."""
import argparse
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from windows_smoke import click, pixel, post, rect, send_key, user, wait_for, windows


def build(stage, blood):
    for folder in ("src", "native"):
        shutil.copytree(ROOT / folder, stage / folder)
    shutil.copy2(ROOT / "package.blood", stage)
    shutil.copy2(ROOT / "examples/hello.blood", stage)
    render = stage / "native/render_win.cpp"
    code = render.read_text(encoding="utf-8")
    # Delay the initial worker until its replacement has tried to start.
    # Let the replacement's 50 ms software-show timer expire too. No external
    # redraw should be necessary to wake the idle app and retry the handoff.
    hooks = {
        "auto p = (Upgrade *)data;": """
            auto p = (Upgrade *)data;
            static LONG started = 0;
            if (InterlockedIncrement(&started) == 1) {
                for (int i = 0; i < 300 && !GetPropW(p->win, L"Probe.Blocked"); ++i) Sleep(10);
                Sleep(250);
            }""",
        "hr = raw->EndDraw();": """
            hr = raw->EndDraw();
            static int frame = 0;
            if (++frame == 2 && SUCCEEDED(hr)) hr = D2DERR_RECREATE_TARGET;""",
        "if (!beginInFlight(p)) {": """
            if (!beginInFlight(p)) {
                SetPropW(win, L"Probe.Blocked", (HANDLE)1);""",
        "s->target->BeginDraw();": """
            auto dims = s->target->GetPixelSize();
            SetPropW(win, L"Probe.TargetSize", (HANDLE)(uintptr_t)MAKELONG(dims.width, dims.height));
            s->target->BeginDraw();""",
    }
    for old, new in hooks.items():
        if code.count(old) != 1:
            raise RuntimeError(f"Unexpected recovery hook: {old}")
        code = code.replace(old, new)
    render.write_text(code, encoding="utf-8")
    env = os.environ.copy()
    env.pop("BLOOD_DB", None)
    env["PATH"] = str(Path(os.environ["ProgramFiles"]) / "LLVM/bin") + os.pathsep + env["PATH"]
    subprocess.run([blood, "build", "salty.hello.main", "-o", "recovery.exe"], cwd=stage,
                   env=env, check=True, timeout=180)


def verify_switch(proc, hwnd):
    # The final composite is the visible result. Keep client DC observations
    # in the log too, as they can differ for an accelerated presentation.
    user.ClientToScreen.argtypes = [w.HWND, c.POINTER(w.POINT)]
    def pixels():
        width, height = rect(hwnd)
        pt = w.POINT(width // 2 - 10, height // 2 + 17)
        client = pixel(hwnd, pt.x, pt.y)
        if not user.ClientToScreen(hwnd, c.byref(pt)):
            raise c.WinError(c.get_last_error())
        return client, pixel(None, pt.x, pt.y)

    def expect(state, color):
        try:
            wait_for(proc, lambda: pixels()[1] == color)
        finally:
            info = user.GetPropW(hwnd, "Probe.TargetSize") or 0
            print(state, "client", rect(hwnd), "target", (info & 65535, info >> 16),
                  "client and desktop pixels", [hex(p) for p in pixels()])

    width, height = rect(hwnd)
    expect("off", 0xffffff)
    click(hwnd, width // 2, height // 2 + 17)
    expect("on", 0x88ad21)
    send_key(hwnd, 32)
    expect("off", 0xffffff)
    if not user.MoveWindow(hwnd, 60, 60, 612, 420, True):
        raise c.WinError(c.get_last_error())
    wait_for(proc, lambda: rect(hwnd)[0] != width)
    expect("resized", 0xffffff)


def exercise(stage):
    user.GetPropW.argtypes = [w.HWND, w.LPCWSTR]
    user.GetPropW.restype = w.HANDLE
    user.SetWindowPos.argtypes = [w.HWND, w.HWND, w.INT, w.INT, w.INT, w.INT, w.UINT]
    proc = subprocess.Popen([stage / "recovery.exe"], cwd=stage, env=dict(os.environ, SALTY_D2D="adaptive"))
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("SaltyUI Lights"))
        if user.GetDpiForWindow(hwnd) != 96:
            raise RuntimeError("This pixel check needs a 96 DPI desktop")
        user.SetWindowPos(hwnd, w.HWND(-1), 60, 60, 0, 0, 0x51)
        wait_for(proc, lambda: user.GetPropW(hwnd, "Probe.Blocked"))
        wait_for(proc, lambda: user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"))
        if user.GetPropW(hwnd, "SaltyUI.Render.Pending"):
            raise RuntimeError("An upgrade was still pending after recovery")
        verify_switch(proc, hwnd)
        post(hwnd, 0x10)
        if proc.wait(timeout=8) != 0:
            raise RuntimeError("Recovery probe failed to close")
        print("Delayed hardware handoff recovered from simulated second-frame target loss.")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--blood", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="salty-recovery-") as work:
        build(Path(work), args.blood.resolve(strict=True))
        exercise(Path(work))
