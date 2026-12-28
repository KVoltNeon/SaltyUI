"""Windows Atlas throughput probe. Each observed scroll permits the next input."""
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
import subprocess
import sys
import time

if sys.platform != "win32":
    raise SystemExit("Run on a visible Windows desktop.")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "bench"))
from windows_lights import REF, ROOT, checked, cpu_ticks, machine, snapshot
from windows_smoke import click, gdi, post, rect, user, wait_for, windows


TITLES = {"salty": "Atlas | SaltyUI", "adaptive": "Atlas | SaltyUI", "rune": "Atlas | Rune", "gpui": "Atlas | GPUI",
          "baseline": "Atlas | SaltyUI"}
EXAMPLE = "target/release/examples/salty_premium.exe"
CLIENT = (1200, 800)
BUTTON = (1059, 36)
MARKER = (580, 656)
TILES = [(96, 523), (612, 550), (972, 604)]
# GetPixel returns COLORREF, with the red channel in the low byte.
PAPER = 0xF2F7F7
OFF = 0x20241C
ON = 0x6AF8D6


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def place(hwnd):
    if user.GetDpiForWindow(hwnd) != 96:
        raise RuntimeError("Use the 96 DPI benchmark display.")
    if user.GetSystemMetrics(0) < 1280 or user.GetSystemMetrics(1) < 900:
        raise RuntimeError("The 1200x800 client and its Windows frame must be fully visible.")
    width, height = rect(hwnd)
    outer = w.RECT()
    checked(user.GetWindowRect(hwnd, c.byref(outer)))
    checked(user.SetWindowPos(hwnd, -1, 32, 32, CLIENT[0] + outer.right - outer.left - width,
                              CLIENT[1] + outer.bottom - outer.top - height, 0x10 | 0x40))
    if rect(hwnd) != CLIENT:
        raise RuntimeError(f"Expected {CLIENT} client pixels, got {rect(hwnd)}.")
    origin = w.POINT()
    checked(user.ClientToScreen(hwnd, c.byref(origin)))
    return origin.x, origin.y


def wheel(hwnd, direction, position):
    post(hwnd, 0x200, 0, (579 if direction >> 31 else 581) | (560 << 16))
    post(hwnd, 0x200, 0, 580 | (560 << 16))
    post(hwnd, 0x20A, direction, position)


def exercise(name, exe, pairs):
    env = os.environ.copy()
    env["ATLAS_REDUCED"] = "1"
    env.pop("SALTY_D2D", None)
    if name == "salty":
        env["SALTY_D2D"] = "default"
    proc = subprocess.Popen([str(exe)], cwd=ROOT, env=env)
    dc = None
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get(TITLES[name]), timeout=25)
        ox, oy = place(hwnd)
        dc = checked(user.GetDC(None))

        def pixel(x, y):
            value = gdi.GetPixel(dc, ox + x, oy + y)
            if value == 0xFFFFFFFF:
                raise RuntimeError("The benchmark client is outside the available display.")
            return value

        def tiles(dy):
            return [pixel(x, y + dy) for x, y in TILES]

        # GPUI fetches images asynchronously. Wait for distinct tile pixels
        # before calibrating a visible 96-pixel shift on all three columns.
        wait_for(proc, lambda: pixel(*BUTTON) == OFF and PAPER not in tiles(0)
                 and len(set(tiles(0))) == 3 and pixel(*MARKER) != PAPER)
        # The Windows opening animation can briefly resample a ready texture.
        if name in ("adaptive", "baseline"):
            user.GetPropW.argtypes = [w.HWND, w.LPCWSTR]
            user.GetPropW.restype = w.HANDLE
            wait_for(proc, lambda: user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"))
        time.sleep(0.5)
        post(hwnd, 0x200, 0, 1102 | (36 << 16))
        click(hwnd, 1102, 36)
        wait_for(proc, lambda: pixel(*BUTTON) == ON)
        click(hwnd, 1102, 36)
        # Moving away restores the off color on hosts with a button hover state.
        post(hwnd, 0x200, 0, 580 | (560 << 16))
        wait_for(proc, lambda: pixel(*BUTTON) == OFF)
        time.sleep(0.2)
        position = ((ox + 580) & 0xFFFF) | (((oy + 560) & 0xFFFF) << 16)
        down, up = (0x10000 - 120) << 16, 120 << 16
        home = tiles(0)
        photo = pixel(*MARKER)
        if photo == PAPER or home == tiles(-96):
            raise RuntimeError("No contrast at the scroll markers.")
        for _ in range(2):
            wheel(hwnd, down, position)
            wait_for(proc, lambda: tiles(-96) == home and pixel(*MARKER) == PAPER)
            if pixel(*BUTTON) != OFF:
                raise RuntimeError("The header moved during scroll.")
            wheel(hwnd, up, position)
            wait_for(proc, lambda: tiles(0) == home and pixel(*MARKER) == photo)

        # Measure the observer's read cost separately, with no input in flight.
        time.sleep(0.25)
        read = gdi.GetPixel
        x, y = ox + MARKER[0], oy + MARKER[1]
        clock = time.perf_counter_ns
        baseline = []
        for _ in range(24):
            start = clock()
            actual = read(dc, x, y)
            baseline.append(clock() - start)
            if actual != photo:
                raise RuntimeError("Unstable marker before the trial.")

        steps = [(down, PAPER), (up, photo)] * pairs
        intervals, polls = [], []
        before = snapshot(proc)
        child_start = cpu_ticks(proc)
        observer_start = time.process_time_ns()
        first = previous = clock()
        for direction, target in steps:
            wheel(hwnd, direction, position)
            count = 0
            while True:
                actual = read(dc, x, y)
                stamp = clock()
                count += 1
                if actual == target:
                    break
                if actual == 0xFFFFFFFF or stamp - previous > 3_000_000_000:
                    raise RuntimeError(
                        f"{name} transition {len(intervals) + 1}: "
                        f"COLORREF {actual:08x}, expected {target:08x}, exit {proc.poll()}"
                    )
            intervals.append(stamp - previous)
            polls.append(count)
            previous = stamp
        observer_cpu = time.process_time_ns() - observer_start
        child_cpu = cpu_ticks(proc) - child_start
        after = snapshot(proc)
        if tiles(0) != home or pixel(*BUTTON) != OFF or rect(hwnd) != CLIENT:
            raise RuntimeError("Unexpected final image, header or client size.")
        post(hwnd, 0x10)
        if proc.wait(8) != 0:
            raise RuntimeError(f"{name} exited with {proc.returncode}.")
        return {
            "app": name, "elapsed_ns": previous - first,
            "intervals_ns": intervals, "reads_per_interval": polls,
            "scrolls_per_second": round(len(intervals) * 1e9 / (previous - first), 3),
            "home_colorref": photo, "tile_colorrefs": home,
            "stationary_getpixel_ns": baseline, "observer_cpu_ns": observer_cpu,
            "child_cpu_100ns": child_cpu, "before": before, "after": after,
        }
    finally:
        if dc:
            user.ReleaseDC(None, dc)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(8)


def summarize(trials):
    values = sorted(ns / 1e6 for trial in trials for ns in trial["intervals_ns"])
    rates = [trial["scrolls_per_second"] for trial in trials]
    return {
        "trials": len(trials),
        "observed_scrolls": len(values),
        "median_trial_scrolls_per_second": round(statistics.median(rates), 3),
        "interval_ms": {
            "median": round(statistics.median(values), 3),
            "p95": round(values[math.ceil(0.95 * len(values)) - 1], 3),
            "p99": round(values[math.ceil(0.99 * len(values)) - 1], 3),
            "max": round(values[-1], 3),
        },
        "at_least_50_ms": sum(ms >= 50 for ms in values),
        "at_least_100_ms": sum(ms >= 100 for ms in values),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apps", nargs="+", choices=TITLES, default=['adaptive','rune','gpui'])
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--pairs", type=int, default=40)
    parser.add_argument("--salty", type=Path, default=ROOT / "build/gui/atlas.exe")
    parser.add_argument("--baseline", type=Path, default=REF / "salty-020/build/atlas-gui.exe")
    parser.add_argument("--rune", type=Path, default=REF / "rune" / EXAMPLE)
    parser.add_argument("--gpui", type=Path, default=REF / "gpui" / EXAMPLE)
    parser.add_argument("--output", type=Path, default=ROOT / "build/atlas-scroll.json")
    args = parser.parse_args()
    if args.rounds < 1 or args.pairs < 1 or len(set(args.apps)) != len(args.apps):
        parser.error("Select distinct applications and positive counts.")
    programs = {name: getattr(args, 'salty' if name == 'adaptive' else name).resolve(strict=True) for name in args.apps}
    trials = []
    data = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "source_pins": json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8")),
        "binary_sha256": {name: digest(path) for name, path in programs.items()},
        "asset_sha256": [digest(ROOT / f"assets/atlas/{i}.jpg") for i in range(7)],
        "machine": machine(), "client": CLIENT, "dpi": 96, "ATLAS_REDUCED": "1",
        "sensor": MARKER, "down_colorref": PAPER,
        "method": "Alternating -120,+120 WM_MOUSEWHEEL. Next input follows visible target pixel.",
        "unmeasured": ["per-present frame time", "heap allocations", "physical input latency"],
        "pairs_per_trial": args.pairs, "trials": trials,
    }
    for i in range(args.rounds):
        shift = i % len(args.apps)
        for name in args.apps[shift:] + args.apps[:shift]:
            trial = exercise(name, programs[name], args.pairs)
            trials.append(trial)
            print(i + 1, name, trial["scrolls_per_second"], "observed scrolls/s", flush=True)
            time.sleep(0.25)
    data["summary"] = {name: summarize([t for t in trials if t["app"] == name]) for name in programs}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data["summary"], indent=2))


if __name__ == "__main__":
    main()
