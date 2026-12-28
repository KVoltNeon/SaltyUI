"""Measure one control in fresh, separate Windows processes. No pip dependencies."""

import argparse
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from windows_smoke import ROOT, click, gdi, post, rect, user, windows

K = c.WinDLL("kernel32", use_last_error=True)
K.GetProcessTimes.argtypes = [w.HANDLE] + [c.POINTER(c.c_uint64)] * 4
K.GetSystemTimes.argtypes = [c.POINTER(c.c_uint64)] * 3
K.GetProcessHandleCount.argtypes = [w.HANDLE, c.POINTER(w.DWORD)]
K.QueryProcessCycleTime.argtypes = [w.HANDLE, c.POINTER(c.c_uint64)]
user.GetWindowRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
user.ClientToScreen.argtypes = [w.HWND, c.POINTER(w.POINT)]
user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]
user.GetGuiResources.argtypes = [w.HANDLE, w.DWORD]
user.GetGuiResources.restype = w.DWORD
REF = ROOT.parent / "SaltyUI-references"
TITLES = {"salty": "SaltyUI Lights", "rune": "Hello", "gpui": "GPUI Lights"}


class Memory(c.Structure):
    _fields_ = [
        ("cb", w.DWORD), ("faults", w.DWORD),
        ("peak_ws", c.c_size_t), ("ws", c.c_size_t),
        ("peak_paged", c.c_size_t), ("paged", c.c_size_t),
        ("peak_nonpaged", c.c_size_t), ("nonpaged", c.c_size_t),
        ("pagefile", c.c_size_t), ("peak_pagefile", c.c_size_t),
        ("private", c.c_size_t),
    ]


K.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, c.POINTER(Memory), w.DWORD]


def checked(result):
    if not result:
        raise c.WinError(c.get_last_error())
    return result


def cpu_ticks(process=None):
    if process:
        fields = [c.c_uint64() for _ in range(4)]
        checked(K.GetProcessTimes(process._handle, *map(c.byref, fields)))
        return fields[2].value + fields[3].value
    fields = [c.c_uint64() for _ in range(3)]
    checked(K.GetSystemTimes(*map(c.byref, fields)))
    return tuple(field.value for field in fields)


def snapshot(process):
    mem = Memory()
    mem.cb = c.sizeof(mem)
    handles = w.DWORD()
    checked(K.K32GetProcessMemoryInfo(process._handle, c.byref(mem), mem.cb))
    checked(K.GetProcessHandleCount(process._handle, c.byref(handles)))
    return {
        "working_set_bytes": mem.ws, "peak_working_set_bytes": mem.peak_ws,
        "private_bytes": mem.private, "page_faults": mem.faults,
        "handles": handles.value, "gdi_objects": user.GetGuiResources(process._handle, 0),
        "user_objects": user.GetGuiResources(process._handle, 1),
    }


def idle_measurement(process, duration):
    system = cpu_ticks()
    start = time.perf_counter()
    ticks = cpu_ticks(process)
    cycles_start = c.c_uint64()
    cycles_end = c.c_uint64()
    checked(K.QueryProcessCycleTime(process._handle, c.byref(cycles_start)))
    time.sleep(duration)
    elapsed = time.perf_counter() - start
    checked(K.QueryProcessCycleTime(process._handle, c.byref(cycles_end)))
    delta = cpu_ticks(process) - ticks
    idle, kernel, user_time = (b - a for a, b in zip(system, cpu_ticks()))
    return {
        "duration_s": round(elapsed, 4), "cpu_ms": delta / 10_000,
        "process_cycles": cycles_end.value - cycles_start.value,
        "cpu_pct_one_core": round(delta / (100_000 * elapsed), 4),
        "system_busy_pct": round(100 - 100 * idle / max(1, kernel + user_time), 2),
    }


def elapsed(start):
    return round((time.perf_counter() - start) * 1000, 3)


def fit(hwnd):
    initial = rect(hwnd)
    if user.GetDpiForWindow(hwnd) != 96:
        raise RuntimeError("The fixture and sample coordinates require a 96 DPI primary display.")
    wr = w.RECT()
    checked(user.GetWindowRect(hwnd, c.byref(wr)))
    # Position our own window above overlapping applications without moving
    # the cursor or synthesizing user input outside the test process.
    width = 320 + wr.right - wr.left - initial[0]
    height = 200 + wr.bottom - wr.top - initial[1]
    checked(user.SetWindowPos(hwnd, -1, 180, 180, width, height, 0x10 | 0x40))
    if rect(hwnd) != (320, 200):
        raise RuntimeError(f"Expected a 320x200 client, got {rect(hwnd)}")
    origin = w.POINT()
    checked(user.ClientToScreen(hwnd, c.byref(origin)))
    return origin, initial


def sample(dc, origin, client_x):
    color = gdi.GetPixel(dc, origin.x + client_x, origin.y + 117)
    if color == 0xffffffff:
        raise RuntimeError("Screen sampling failed.")
    return tuple((color >> shift) & 255 for shift in (0, 8, 16))


def distance(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


def wait_for_switch(dc, origin, name, process, start):
    expected = (38, 39, 40) if name == "rune" else (89, 96, 116)
    while elapsed(start) < 10000 and process.poll() is None:
        # Require the colored track and the opposite white knob to reject
        # intermediate solid white, unpainted and stale desktop frames.
        if distance(sample(dc, origin, 170), expected) <= 6 and min(sample(dc, origin, 150)) >= 240:
            return elapsed(start)
    raise RuntimeError(f"Did not observe the {name} switch. Check visibility and display settings.")


def toggle(hwnd, dc, origin, index):
    x = 170 if index % 2 == 0 else 150
    baseline = sample(dc, origin, x)
    if min(baseline) > 235:
        raise RuntimeError("The preceding transition did not complete.")
    # Spread clicks across the display refresh period, deterministically.
    time.sleep((index % 7) / 1000)
    start = time.perf_counter()
    click(hwnd, 160, 117)
    previous = baseline
    changes = []
    reads = 0
    while elapsed(start) < 2000:
        value = sample(dc, origin, x)
        stamp = elapsed(start)
        reads += 1
        if distance(value, previous) >= 8:
            changes.append(stamp)
            previous = value
        if changes and min(value) >= 240:
            return {
                "direction": "on" if x == 170 else "off",
                "first_change_ms": changes[0], "knob_arrival_ms": stamp,
                "visible_sample_changes_ms": changes, "screen_reads": reads,
            }
    raise RuntimeError(f"Switch failed to toggle at x={x}, baseline={baseline}, last={previous}")


def trial(name, exe, idle_seconds, clicks):
    start = time.perf_counter()
    process = subprocess.Popen([str(exe)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    dc = None
    try:
        while elapsed(start) < 10000 and process.poll() is None:
            hwnd = windows(process.pid).get(TITLES[name])
            if hwnd:
                break
            time.sleep(.001)
        else:
            raise RuntimeError(f"No window from {name}, exit code {process.poll()}.")
        window_ms = elapsed(start)
        origin, initial = fit(hwnd)
        dc = checked(user.GetDC(None))
        pixel_ms = wait_for_switch(dc, origin, name, process, start)
        time.sleep(2.0)
        first = snapshot(process)
        idle = idle_measurement(process, idle_seconds)
        toggles = []
        for index in range(clicks):
            toggles.append(toggle(hwnd, dc, origin, index))
            time.sleep(.4)
        last = snapshot(process)
        closed = time.perf_counter()
        post(hwnd, 0x10)
        if process.wait(5) != 0:
            raise RuntimeError(f"{name} exited with {process.returncode}")
        return {
            "app": name, "initial_client": initial, "window_ms": window_ms, "switch_ms": pixel_ms,
            "idle": idle, "before": first, "after": last, "clicks": toggles, "exit_ms": elapsed(closed),
        }
    finally:
        if dc:
            user.ReleaseDC(None, dc)
        if process.poll() is None:
            process.kill()
            process.wait()


def summary(records, name):
    trials = [record for record in records if record["app"] == name]
    clicks = [click for record in trials for click in record["clicks"]]
    metrics = {
        "process_to_switch_ms": [r["switch_ms"] for r in trials],
        "input_to_change_ms": [e["first_change_ms"] for e in clicks],
        "input_to_knob_ms": [e["knob_arrival_ms"] for e in clicks],
        "private_mib": [r["before"]["private_bytes"] / (1024**2) for r in trials],
        "working_set_mib": [r["before"]["working_set_bytes"] / (1024**2) for r in trials],
        "idle_cpu_pct_one_core": [r["idle"]["cpu_pct_one_core"] for r in trials],
    }
    return {
        key: {"n": len(values), "min": round(min(values), 3),
              "median": round(statistics.median(values), 3), "max": round(max(values), 3)}
        for key, values in metrics.items()
    }


def machine():
    query = """
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $os = Get-CimInstance Win32_OperatingSystem
    $gpu = Get-CimInstance Win32_VideoController | Where-Object CurrentRefreshRate | Select-Object -First 1
    [ordered]@{
        os = $os.Caption; version = $os.Version; cpu = $cpu.Name.Trim()
        logical_processors = $cpu.NumberOfLogicalProcessors; memory_kib = $os.TotalVisibleMemorySize
        display_adapter = $gpu.Name; driver = $gpu.DriverVersion
        resolution = @($gpu.CurrentHorizontalResolution, $gpu.CurrentVerticalResolution)
        refresh_hz = $gpu.CurrentRefreshRate
    } | ConvertTo-Json
    """
    return json.loads(subprocess.check_output(["powershell.exe", "-NoProfile", "-Command", query]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--clicks", type=int, default=6)
    parser.add_argument("--idle", type=float, default=3.0)
    parser.add_argument("--salty", type=Path, default=ROOT / "build" / "hello.exe")
    parser.add_argument("--rune", type=Path, default=REF / "rune/target/release/hello.exe")
    parser.add_argument("--gpui", type=Path, default=REF / "gpui/target/release/examples/salty_lights.exe")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "windows-lights.json")
    args = parser.parse_args()
    if min(args.rounds, args.clicks, args.idle) <= 0:
        parser.error("Use positive counts and idle duration.")
    programs = {name: getattr(args, name).resolve(strict=True) for name in TITLES}
    records = []
    data = {
        "utc": datetime.now(timezone.utc).isoformat(), "machine": machine(),
        "client": [320, 200], "dpi": 96, "method": "fresh process, warm OS, desktop GetPixel",
        "binary_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in programs.items()},
        "trials": records,
        "source": json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8")),
        "unmeasured": ["disk-cold startup", "physical input", "per-present frame times", "heap allocation counts"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for i in range(args.rounds):
        names = list(TITLES)
        rotate = i % len(names)
        for name in names[rotate:] + names[:rotate]:
            result = trial(name, programs[name], args.idle, args.clicks)
            records.append(result)
            print(f"{i+1} {name}  first switch {result['switch_ms']} ms", flush=True)
            time.sleep(.25)
    data["summary"] = {name: summary(records, name) for name in TITLES}
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data["summary"], indent=2))


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("Windows desktop required.")
    main()
