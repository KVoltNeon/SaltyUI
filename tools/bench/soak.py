"""Bounded Win32 resource and teardown test for the native Lights executable."""

import argparse
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from windows_lights import ROOT, checked, click, elapsed, machine, post, rect, snapshot, user, windows
from windows_smoke import pixel, send_key, wait_for

user.IsWindow.argtypes = [w.HWND]


def exercise(process, seconds):
    hwnd = wait_for(process, lambda: windows(process.pid).get("SaltyUI Lights"))
    dpi = user.GetDpiForWindow(hwnd)
    scale = dpi / 96.0
    bounds = w.RECT()
    checked(user.GetWindowRect(hwnd, c.byref(bounds)))
    width, height = rect(hwnd)
    dx = bounds.right - bounds.left - width
    dy = bounds.bottom - bounds.top - height
    on = False

    def painted():
        color = pixel(hwnd, width // 2 - round(10 * scale), height // 2 + round(17 * scale))
        return color == (0x88ad21 if on else 0xffffff)

    def resize(large):
        nonlocal width, height
        width, height = (round(n * scale) for n in ((560, 360) if large else (320, 200)))
        # Moving a hardware surface behind every other window can suspend
        # presentation. Keep the window's original z-order while polling its DC.
        checked(user.MoveWindow(hwnd, 90, 90, width + dx, height + dy, True))
        wait_for(process, lambda: rect(hwnd) == (width, height) and painted(), timeout=3)

    def toggle(pointer):
        nonlocal on
        if pointer:
            click(hwnd, width // 2, height // 2 + round(17 * scale))
        else:
            send_key(hwnd, 32)
        on = not on
        try:
            wait_for(process, painted, timeout=3)
        except TimeoutError as error:
            current = pixel(hwnd, width // 2 - round(10 * scale), height // 2 + round(17 * scale))
            raise RuntimeError(f"Expected on={on}, pointer={pointer}, client={rect(hwnd)}, pixel={current:#x}") from error
        time.sleep(.025)

    wait_for(process, painted)
    for large in (True, False):
        resize(large)
        for index in range(16):
            toggle(index % 2 == 0)
    time.sleep(.25)
    changes = resizes = 0
    start = time.perf_counter()
    samples = []

    def record():
        samples.append({"ms": elapsed(start), "toggles": changes, "resizes": resizes, **snapshot(process)})

    record()
    while time.perf_counter() - start < seconds:
        # Each group ends at the original state and size for comparable samples.
        for large in (True, False):
            resize(large)
            resizes += 1
            for index in range(32):
                toggle(index % 2 == 0)
                changes += 1
        record()
    time.sleep(1)
    record()
    drift = {key: samples[-1][key] - samples[0][key] for key in
             ("working_set_bytes", "private_bytes", "handles", "gdi_objects", "user_objects")}
    close = time.perf_counter()
    post(hwnd, 0x10)
    code = process.wait(5)
    close_ms = elapsed(close)
    if code or user.IsWindow(hwnd) or windows(process.pid):
        raise RuntimeError(f"Window teardown failed, exit code {code}.")
    return {
        "dpi": dpi, "requested_seconds": seconds, "active_ms": samples[-2]["ms"],
        "warmup_toggles": 32, "warmup_resizes": 2,
        "clicks": changes // 2, "space_presses": changes // 2, "resizes": resizes,
        "drift": drift, "exit_code": code, "close_to_exit_ms": close_ms,
        "window_destroyed": True, "samples": samples,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=75)
    parser.add_argument("--exe", type=Path, default=ROOT / "build/hello.exe")
    parser.add_argument("--output", type=Path, default=ROOT / "build/windows-soak.json")
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("Choose a positive duration.")
    exe = args.exe.resolve(strict=True)
    data = {
        "utc": datetime.now(timezone.utc).isoformat(), "machine": machine(),
        "binary_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
        "d2d": os.environ.get("SALTY_D2D", "default"),
    }
    process = subprocess.Popen([str(exe)])
    try:
        data.update(exercise(process, args.seconds))
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in data.items() if k != "samples"}, indent=2))


if __name__ == "__main__":
    main()
