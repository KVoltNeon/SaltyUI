"""Short Windows-only Atlas observer test. One visible client, no clicks or activation."""
import argparse
import json
import math
import os
from pathlib import Path
from statistics import median
import subprocess
import time

from compare import (ROOT, PAPER, c, w, checked, digest, distance, machine, place, post, ready,
                     rgb, user, wheel, windows, wheel_observer as observer)


def run(exe):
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
    report = dict(machine=machine(), dpi=96, exe_sha256=digest(exe), trials=trials,
                  diagnostic=observer.metadata(origin), foreground_checks=0,
                  method="One adaptive Atlas process, 4 blocks of 12 wheel events, no clicks or capture")
    proc = subprocess.Popen([exe], cwd=ROOT, env=env, startupinfo=startup)
    hwnd = dc = None
    try:
        stop = time.monotonic()+8

        def guard():
            if proc.poll() is not None or time.monotonic() > stop:
                raise RuntimeError("Atlas exited early or exceeded test time")
            if hwnd and user.GetForegroundWindow() == hwnd:
                raise RuntimeError("Test client activated")
            report["foreground_checks"] += 1

        while not hwnd:
            guard()
            hwnd = windows(proc.pid).get("Atlas | SaltyUI")
            time.sleep(.005)
        guard()
        pt = place(hwnd)  # SWP_NOACTIVATE
        dc = checked(user.GetDC(None))

        def read(x, y):
            guard()
            return rgb(dc, pt, x, y)

        while not user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"):
            guard()
            time.sleep(.01)
        post(hwnd, 0x200, 0, 580 | (560 << 16))
        # The upgrade flag alone does not establish a fully painted client.
        # Wait for all seven image regions, within the same overall limit.
        while not ready(read):
            guard()
            time.sleep(.03)
        arch = read(580, 656)
        for i in range(2):
            for phase in observer.variants(True, i):
                track = observer.WheelObserver(phase, origin)
                for j in range(12):
                    down = j%2 == 0
                    track.observe(arch if down else PAPER, PAPER if down else arch, -120 if down else 120,
                                  read=read, post=lambda d: wheel(hwnd,pt,d), poll=proc.poll, distance=distance)
                trials.append(dict(round=i+1, app="adaptive", variant=phase, observer=track.samples))
        if not ready(read):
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
    report["differences"] = observer.paired_differences(trials)
    report["summary_ms"] = {}
    for variant in observer.variants(True, 0):
        rows = [s for trial in trials if trial["variant"] == variant for s in trial["observer"]]
        times = sorted(s["latency_ns"]/1e6 for s in rows)
        report["summary_ms"][variant] = dict(n=len(times), median=median(times),
            p95=times[math.ceil(.95*len(times))-1], maximum=max(times), over_30=sum(t>=30 for t in times),
            prior_read_median=median(s["prior"]["duration_ns"] for s in rows)/1e6,
            prior_to_post_median=median(s["prior_end_to_post_ns"] for s in rows)/1e6)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/"build/atlas-phase.json")
    parser.add_argument("--exe", type=Path, default=ROOT/"build/gui/atlas.exe")
    args = parser.parse_args()
    result = run(args.exe.resolve())
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result["summary_ms"], result["foreground_checks"], "foreground checks")
