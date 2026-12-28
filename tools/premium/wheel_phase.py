"""Short Windows-only Atlas observer test. One visible client, no clicks or activation."""
import argparse
import json
import math
import os
from pathlib import Path
from statistics import median
import subprocess
import time

from compare import (ROOT, REF, PAPER, POINTS, ClientFrame, c, w, checked, digest, distance, machine,
                     place, post, ready, rgb, user, wheel, windows, wheel_observer as observer)


def run(exe, host=None, *, paired=False, label="adaptive"):
    if user.GetDpiForSystem() != 96 or user.GetSystemMetrics(0) < 1280 or user.GetSystemMetrics(1) < 900:
        raise RuntimeError("Requires a 96 DPI unobstructed primary display at least 1280 x 900")
    user.GetForegroundWindow.restype = w.HWND
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 4  # SW_SHOWNOACTIVATE on first ShowWindow
    env = dict(os.environ, ATLAS_REDUCED="1")
    env.pop("SALTY_D2D", None)
    origin = time.perf_counter_ns()
    trials = []
    report = dict(machine=host or machine(), dpi=96, exe_sha256=digest(exe), trials=trials,
                  diagnostic=observer.metadata(origin), foreground_checks=0,
                  method="One adaptive Atlas process, 12 events per block, no clicks or activation")
    before = user.GetForegroundWindow()
    if not before:
        raise RuntimeError("No foreground desktop")
    launch = time.perf_counter()
    proc = subprocess.Popen([exe], cwd=ROOT, env=env, startupinfo=startup)
    hwnd = dc = None
    try:
        stop = time.monotonic()+(5 if paired else 8)

        def guard():
            if proc.poll() is not None or time.monotonic() > stop:
                raise RuntimeError("Atlas exited early or exceeded test time")
            if user.GetForegroundWindow() != before:
                raise RuntimeError("Foreground changed during the test")
            report["foreground_checks"] += 1

        while not hwnd:
            guard()
            hwnd = windows(proc.pid).get("Atlas | SaltyUI")
            time.sleep(.005)
        guard()
        # Also suppress activation from incidental mouse input after launch.
        user.GetWindowLongW.argtypes = [w.HWND, c.c_int]
        user.SetWindowLongW.argtypes = [w.HWND, c.c_int, w.LONG]
        user.WindowFromPoint.argtypes = [w.POINT]
        user.WindowFromPoint.restype = w.HWND
        previous = user.GetWindowLongW(hwnd, -20)
        user.SetWindowLongW(hwnd, -20, previous | 0x08000000)
        if not user.GetWindowLongW(hwnd, -20) & 0x08000000:
            raise RuntimeError("Could not set WS_EX_NOACTIVATE")
        pt = place(hwnd)  # SWP_NOACTIVATE
        dc = checked(user.GetDC(None))
        marks = ((1059, 36), (10, 50), *POINTS)

        def covered():
            return [(x, y) for x, y in marks
                    if user.WindowFromPoint(w.POINT(pt.x+x, pt.y+y)) != hwnd]

        def ensure_visible():
            position = w.POINT()
            checked(user.ClientToScreen(hwnd, c.byref(position)))
            if (position.x, position.y) != (pt.x, pt.y):
                pt.x, pt.y = position.x, position.y
            value = w.DWORD()
            dwm = c.WinDLL("dwmapi")
            if dwm.DwmGetWindowAttribute(w.HWND(hwnd), 14, c.byref(value), 4) == 0 and value.value:
                raise RuntimeError(f"Atlas is cloaked ({value.value})")
            if not user.IsWindowVisible(hwnd) or user.IsIconic(hwnd):
                raise RuntimeError("Atlas is not visible")

        def read(x, y):
            guard()
            return rgb(dc, pt, x, y)

        while not user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"):
            guard()
            time.sleep(.01)
        post(hwnd, 0x200, 0, 580 | (560 << 16))
        ensure_visible()
        # The upgrade flag alone does not establish a fully painted client.
        # Wait for all seven image regions, within the same overall limit.
        frame = ClientFrame(dc)
        try:
            while covered() or not frame.visible(pt):
                guard()
                ensure_visible()
                if time.perf_counter()-launch > 1.1:
                    if blocked := covered():
                        raise RuntimeError(f"Atlas at {(pt.x,pt.y)} occluded at {blocked}, " +
                                           f"topmost={bool(user.GetWindowLongW(hwnd,-20) & 8)}")
                    raise RuntimeError(f"Atlas calibration failed at {(pt.x, pt.y)} " +
                                       str([frame.sample(*p) for p in marks]))
                time.sleep(.02)
        finally:
            frame.close()
        report["ready_ms"] = (time.perf_counter()-launch)*1000
        time.sleep(.12)
        arch = read(580, 656)
        if distance(arch, PAPER) < 80:
            raise RuntimeError("Missing photo marker")
        variants = (observer.AFTER,) if paired else observer.variants(True, 0)
        for i in range(2):
            for phase in (variants if paired else observer.variants(True, i)):
                track = observer.WheelObserver(phase, origin)
                for j in range(12):
                    down = j%2 == 0
                    track.observe(arch if down else PAPER, PAPER if down else arch, -120 if down else 120,
                                  read=read, post=lambda d: wheel(hwnd,pt,d), poll=proc.poll, distance=distance)
                trials.append(dict(round=i+1, app=label, variant=phase, observer=track.samples))
        if covered() or not ready(read):
            raise RuntimeError("Expected restored Atlas view")
    finally:
        if dc:
            user.ReleaseDC(None, dc)
        if proc.poll() is None:
            if hwnd:
                post(hwnd, 0x10)
            try:
                proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    if proc.returncode:
        raise RuntimeError("Atlas failed to close normally")
    if not paired:
        report["differences"] = observer.paired_differences(trials)
    report["summary_ms"] = {}
    for variant in variants:
        rows = [s for trial in trials if trial["variant"] == variant for s in trial["observer"]]
        times = sorted(s["latency_ns"]/1e6 for s in rows)
        report["summary_ms"][variant] = dict(n=len(times), median=median(times),
            p95=times[math.ceil(.95*len(times))-1], maximum=max(times), over_30=sum(t>=30 for t in times),
            prior_read_median=median(s["prior"]["duration_ns"] for s in rows)/1e6,
            prior_to_post_median=median(s["prior_end_to_post_ns"] for s in rows)/1e6)
    return report


def matched(exe, baseline):
    """Two opposite launch orders. Same wheel posts and polling as compare.py."""
    host = machine()
    paths = {"baseline": baseline, "adaptive": exe}
    launches = []
    for order in (paths, reversed(paths)):
        for name in order:
            row = run(paths[name], host, paired=True, label=name)
            launches.append(row)
            print(name, row["summary_ms"], row["foreground_checks"], "foreground checks", flush=True)
    return dict(machine=host, launches=launches,
                assets={p.name:digest(p) for p in sorted((ROOT/"assets/atlas").glob("*.jpg"))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/"build/atlas-phase.json")
    parser.add_argument("--exe", type=Path, default=ROOT/"build/gui/atlas.exe")
    parser.add_argument("--matched", action="store_true", help="Two quick wheel-only pairs in opposite orders")
    parser.add_argument("--baseline", type=Path, default=REF/"salty-020/build/atlas-gui.exe")
    args = parser.parse_args()
    result = matched(args.exe.resolve(), args.baseline.resolve()) if args.matched else run(args.exe.resolve())
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    if not args.matched:
        print(result["summary_ms"], result["foreground_checks"], "foreground checks")
