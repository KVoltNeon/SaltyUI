"""Run the Atlas applications one at a time on an unobstructed Windows desktop."""
import argparse
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import struct
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.windows_lights import (ROOT, REF, checked, distance, elapsed, idle_measurement,
                                  machine, snapshot)
from windows_smoke import click, gdi, post, rect, user, windows
from capture import capture
from premium import wheel_observer

NAMES = {"salty": "SaltyUI", "software": "SaltyUI", "adaptive": "SaltyUI", "rune": "Rune", "gpui": "GPUI",
         "baseline": "SaltyUI"}
user.GetPropW.argtypes = [w.HWND, w.LPCWSTR]
user.GetPropW.restype = w.HANDLE
INK = (28, 36, 32)
LIME = (214, 248, 106)
PAPER = (247, 247, 242)
# The three photo rows (including the partly exposed last row) are naturally
# different colors. Require chromatic content from all seven asset regions.
POINTS = ((850, 194), (231, 584), (580, 656), (897, 580),
          (90, 792), (490, 792), (1020, 792))


def rgb(dc, pt, x, y):
    value = gdi.GetPixel(dc, pt.x+x, pt.y+y)
    if value == 0xffffffff:
        raise RuntimeError("Desktop read failed")
    return tuple(value >> k & 255 for k in (0, 8, 16))


class ClientFrame:
    """Read all nine markers from one desktop copy, using no saved image."""
    def __init__(self, dc):
        self.dc = dc
        self.pixels = c.c_void_p()
        self.memory = checked(gdi.CreateCompatibleDC(dc))
        info = c.create_string_buffer(struct.pack("<IiiHH24x",40,1200,-800,1,32))
        self.bitmap = checked(gdi.CreateDIBSection(dc, info, 0, c.byref(self.pixels), None, 0))
        self.old = checked(gdi.SelectObject(self.memory, self.bitmap))

    def sample(self, x, y):
        b,g,r = c.string_at(self.pixels.value + (y*1200+x)*4, 3)
        return r,g,b

    def visible(self, pt):
        checked(gdi.BitBlt(self.memory,0,0,1200,800,self.dc,pt.x,pt.y,0x00cc0020))
        checked(gdi.GdiFlush())
        return ready(self.sample)

    def close(self):
        gdi.SelectObject(self.memory,self.old)
        gdi.DeleteObject(self.bitmap)
        gdi.DeleteDC(self.memory)


def ready(read):
    if distance(read(1059, 36), INK) > 28 or distance(read(10, 50), PAPER) > 4:
        return False
    hero, lake, arch, coast, forest, tree, fjord = [read(*pt) for pt in POINTS]
    return (hero[0] > hero[2] + 45 and lake[2] > lake[0] + 12
            and arch[0] > arch[2] + 25 and coast[2] > coast[0] + 10
            and forest[1] > forest[0]+2 and tree[0] > tree[2]+35
            and fjord[2] > fjord[1]+3)


def wait(process, start, condition, limit_ms=3000):
    while elapsed(start) < limit_ms:
        if condition():
            return elapsed(start)
        if process.poll() is not None:
            raise RuntimeError(f"Process exited with {process.returncode}")
    raise TimeoutError("Expected screen state did not appear")


def place(hwnd):
    if user.GetSystemMetrics(0) < 1280 or user.GetSystemMetrics(1) < 900:
        raise RuntimeError("Need an unobstructed primary display of at least 1280 by 900")
    if user.GetDpiForWindow(hwnd) != 96 or rect(hwnd) != (1200, 800):
        raise RuntimeError(f"Need a 1200 by 800 client at 96 DPI. Got {rect(hwnd)}, {user.GetDpiForWindow(hwnd)} DPI")
    checked(user.SetWindowPos(hwnd, -1, 38, 38, 0, 0, 0x1 | 0x10 | 0x40))
    origin = w.POINT()
    checked(user.ClientToScreen(hwnd, c.byref(origin)))
    return origin


def wheel(hwnd, origin, delta):
    x, y = origin.x + 580, origin.y + 560
    post(hwnd, 0x200, 0, (579 if delta < 0 else 581) | (560 << 16))
    post(hwnd, 0x200, 0, 580 | (560 << 16))
    post(hwnd, 0x20a, (delta & 65535) << 16, (x & 65535) | ((y & 65535) << 16))


def trial(name, exe, args, take_picture, *, stdout=subprocess.DEVNULL, observer=None):
    env = dict(os.environ, ATLAS_REDUCED="1")
    env.pop("SALTY_D2D", None)
    if name in ("salty", "software"):
        env["SALTY_D2D"] = "default" if name == "salty" else "software"
    start = time.perf_counter()
    proc = subprocess.Popen([str(exe)], cwd=ROOT, env=env, stdout=stdout, stderr=subprocess.DEVNULL)
    dc = None
    try:
        while elapsed(start) < 12000 and proc.poll() is None:
            hwnd = windows(proc.pid).get("Atlas | " + NAMES[name])
            if hwnd:
                break
            time.sleep(.001)
        else:
            raise RuntimeError(f"{name} did not open, status {proc.poll()}")
        window_ms = elapsed(start)
        pt = place(hwnd)
        dc = checked(user.GetDC(None))
        def read(x, y):
            return rgb(dc, pt, x, y)
        try:
            probe = ClientFrame(dc)
            try:
                first = wait(proc, start, lambda: probe.visible(pt), 12000)
            finally:
                probe.close()
        except TimeoutError:
            print(name, read(1059, 36), [read(*coord) for coord in POINTS])
            raise
        upgrade_ms = None
        adaptive = name in ("adaptive", "baseline")
        if adaptive and not getattr(args, "allow_fallback", False):
            upgrade_ms = wait(proc, start, lambda: user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"))
        time.sleep(.85)
        if adaptive and upgrade_ms is None and user.GetPropW(hwnd, "SaltyUI.Render.Pending"):
            wait(proc, time.perf_counter(), lambda: not user.GetPropW(hwnd, "SaltyUI.Render.Pending"))
        upgraded = bool(user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"))
        if not ready(read):
            raise RuntimeError("Lost initial view")
        colors = [read(*coord) for coord in POINTS]
        before = snapshot(proc)
        idle = idle_measurement(proc, args.idle)
        clicks, scrolls = [], []
        if take_picture:
            capture(proc, hwnd, "atlas-" + name, origin=pt)
        # Send pointer movement separately so frameworks can update hover and
        # picking ahead of time. Coordinates never leave the process's HWND.
        post(hwnd, 0x200, 0, 1102 | (36 << 16))
        time.sleep(.1)
        for i in range(2*args.pairs):
            expected = LIME if i%2 == 0 else INK
            if distance(read(1059, 36), expected) < 60:
                raise RuntimeError("Unexpected save state before click")
            time.sleep(.061 + (i%7)*.001)
            t = time.perf_counter()
            click(hwnd, 1102, 36)
            clicks.append(wait(proc, t, lambda: distance(read(1059, 36), expected) <= 28))
        post(hwnd, 0x200, 0, 580 | (560 << 16))
        time.sleep(.12)
        arch = read(580, 656)
        if distance(arch, PAPER) < 80:
            raise RuntimeError("Expected the arch image")
        for i in range(2*args.pairs):
            down = i%2 == 0
            expected = PAPER if down else arch
            if observer is not None:
                scrolls.append(observer.observe(
                    arch if down else PAPER, expected, -120 if down else 120,
                    read=read, post=lambda delta: wheel(hwnd, pt, delta), poll=proc.poll, distance=distance))
                continue
            time.sleep(.061 + (i%7)*.001)
            previous = arch if down else PAPER
            observed = read(580, 656)
            if distance(observed, previous) > 8:
                raise RuntimeError(f"{name} scroll {i}, expected prior {previous}, observed {observed}")
            t = time.perf_counter()
            wheel(hwnd, pt, -120 if down else 120)
            scrolls.append(wait(proc, t, lambda: distance(read(580, 656), expected) <= 8))
        time.sleep(.12)
        if not ready(read):
            raise RuntimeError("Failed to restore initial scroll position")
        after = snapshot(proc)
        if adaptive and (upgraded != bool(user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"))
                         or user.GetPropW(hwnd, "SaltyUI.Render.Pending")):
            raise RuntimeError("Renderer changed during input measurement")
        t = time.perf_counter()
        post(hwnd, 0x10)
        if proc.wait(timeout=6):
            raise RuntimeError(f"{name} failed to exit cleanly")
        return dict(app=name, window_ms=window_ms, images_ms=first, upgraded_ms=upgrade_ms,
                    upgraded=upgraded, colors=colors, before=before,
                    idle=idle, clicks_ms=clicks, scroll_ms=scrolls, after=after, close_ms=elapsed(t))
    finally:
        if dc:
            user.ReleaseDC(None, dc)
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def summary(records, name):
    rows = [t for t in records if t["app"] == name]
    samples = dict(launch_ms=[t["images_ms"] for t in rows],
                   click_ms=[v for t in rows for v in t["clicks_ms"]],
                   scroll_ms=[v for t in rows for v in t["scroll_ms"]],
                   private_mib=[t["before"]["private_bytes"]/1048576 for t in rows],
                   working_mib=[t["before"]["working_set_bytes"]/1048576 for t in rows],
                   idle_pct_one_core=[t["idle"]["cpu_pct_one_core"] for t in rows])
    return {key: dict(n=len(v), median=round(statistics.median(v),3),
                      p95=round(sorted(v)[math.ceil(.95*len(v))-1],3),
                      min=round(min(v),3), max=round(max(v),3)) for key,v in samples.items()}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--pairs", type=int, default=6)
    parser.add_argument("--idle", type=float, default=2.0)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--apps", nargs="+", choices=NAMES, default=[k for k in NAMES if k != "baseline"])
    parser.add_argument("--baseline", type=Path, default=REF/"salty-020/build/atlas-gui.exe")
    parser.add_argument("--allow-fallback", action="store_true",
                        help="Also accept the same settled software fallback on both virtualized clients")
    args = wheel_observer.parse_options(parser, ROOT/"build"/"atlas.json")
    if min(args.pairs, args.rounds, args.idle) <= 0:
        parser.error("Need positive durations and counts")
    if args.allow_fallback and sorted(args.apps) != ["adaptive", "baseline"]:
        parser.error("Fallback mode requires just --apps baseline adaptive")
    programs = {k: (args.baseline if k == "baseline" else ROOT/"build/gui/atlas.exe" if NAMES[k]=="SaltyUI"
                    else REF/k/"target/release/examples/salty_premium.exe") for k in args.apps}
    trials = []
    data = dict(utc=datetime.now(timezone.utc).isoformat(), machine=machine(), dpi=96,
                method="fresh processes, warm caches, desktop BitBlt readiness, Win32 posted events and desktop GetPixel",
                source=json.loads((ROOT/"upstream.lock.json").read_text(encoding="utf8")),
                git=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                exe_sha256={name:digest(p) for name,p in programs.items()},
                assets={p.name:digest(p) for p in sorted((ROOT/"assets/atlas").glob("*.jpg"))},
                sample_points=POINTS, trials=trials)
    if args.diagnose_wheel:
        data["diagnostic"] = wheel_observer.metadata(time.perf_counter_ns())
    for i in range(args.rounds):
        j = i % len(args.apps)
        launches = ((app, phase) for phase in wheel_observer.variants(args.diagnose_wheel, i)
                    for app in args.apps[j:]+args.apps[:j])
        for name, variant in launches:
            for attempt in range(3):
                try:
                    observer = wheel_observer.WheelObserver(variant, data["diagnostic"]["origin_ns"]) if variant else None
                    result = trial(name, programs[name], args, args.capture and i == 0, observer=observer)
                    if observer:
                        result.update(round=i+1, variant=variant, observer=observer.samples)
                    break
                except (TimeoutError, RuntimeError) as error:
                    print(f"Aborted trial {i+1} {name}: {error}", flush=True)
                    data.setdefault("aborts",[]).append(dict(round=i+1,app=name,error=str(error)))
                    if variant:
                        data["aborts"][-1]["variant"] = variant
                    if attempt == 2:
                        args.output.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
                        raise
                    time.sleep(.5)
            trials.append(result)
            if args.allow_fallback and result["upgraded"] != trials[0]["upgraded"]:
                raise RuntimeError("Cannot compare different adaptive targets")
            args.output.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
            print(i+1, name, " ".join(f"{k}={s['median']}" for k,s in summary([result],name).items()), flush=True)
            time.sleep(.3)
    if args.diagnose_wheel:
        data["differences"] = wheel_observer.paired_differences(trials)
        data["summary"] = {
            name: {v: summary([t for t in trials if t["variant"] == v], name)
                   for v in data["diagnostic"]["variants"]} for name in programs
        }
    else:
        data["summary"] = {name:summary(trials,name) for name in programs}
    args.output.write_text(json.dumps(data, indent=2)+"\n", encoding="utf8")
    print(json.dumps(data["summary"],indent=2))


if __name__ == "__main__":
    main()
