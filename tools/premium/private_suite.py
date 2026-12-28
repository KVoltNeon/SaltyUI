"""Run existing Windows checks against staged HWND targets on a private desktop.

python -B tools/isolated_windows.py --timeout 300 python -B tools/premium/private_suite.py

The only replacement observation is the client pixel source. The blocking
pre-EndDraw copies make these checks unsuitable for measuring display latency.
"""
import argparse
import mmap
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import time
import traceback
import uuid

from private_probe import ROOT, build, desktop, win32process

if not desktop().startswith("SaltyTest-"):
    sys.exit("Use tools/isolated_windows.py first")

import windows_smoke as smoke

PARTS = {
    **{name: (name,) for name in ("hello", "editor", "data", "workspace", "gallery")},
    "atlas": ("atlas",),
    "motion": ("motion",),
    "prism": ("prism",),
    "lifetime": ("atlas", "workspace"),
    "pixels": ("paint_probe", "cache_probe"),
    "recovery": ("hello",),
}


class Frames:
    """One shared section per HWND. The sequence is odd during a copy."""
    def __init__(self):
        self.buffers = {}
        self.name = "Local\\SaltyReadback-"+uuid.uuid4().hex

    def close(self):
        for buf in self.buffers.values():
            buf.close()
        self.buffers.clear()

    def pixel(self, hwnd, x, y):
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        tag = f"{self.name}.{pid}.{hwnd & 0xffffffff}"
        if tag not in self.buffers:
            if smoke.user.GetDpiForWindow(hwnd) != 96:
                raise RuntimeError("Expected 96 DPI")
            self.buffers[tag] = mmap.mmap(-1, 64 + 2048 * 1536 * 4, tagname=tag)
        buf = self.buffers[tag]
        deadline = time.monotonic()+3
        while time.monotonic() < deadline:
            seq, stage, hr, w, h, fmt, owner = struct.unpack_from("<6IQ", buf)
            if not seq or seq & 1 or (w, h) != smoke.rect(hwnd):
                time.sleep(.001)
                continue
            if hr or stage != 5 or fmt != 87 or owner != hwnd:
                raise RuntimeError(f"Private readback failed at {stage}, 0x{hr:08x}, format {fmt}, HWND {owner}")
            if not (0 <= x < w and 0 <= y < h):
                raise ValueError(f"Pixel {(x,y)} outside {(w,h)}")
            b,g,r = struct.unpack_from("BBB", buf, 64+4*(y*w+x))
            if seq == struct.unpack_from("<I", buf)[0]:
                return r | (g << 8) | (b << 16)
        raise TimeoutError(f"Missing stable private frame for {hwnd}, seq {seq}, {w}x{h}, client {smoke.rect(hwnd)}")


def motion(proc, hwnd):
    # Motion has no standalone Windows interaction script. Check its phase
    # indicator and measured timeline together via pointer and keyboard.
    def matches(index):
        return (smoke.pixel(hwnd, 556+index*88, 34) == 0xffffff
                and smoke.pixel(hwnd, 128+index*168, 442) == 0xe34b59)

    smoke.wait_for(proc, lambda: smoke.pixel(hwnd, 10, 10) == 0xfcfdfd)
    smoke.click(hwnd, 43, 442)
    smoke.send_key(hwnd, 36)
    smoke.wait_for(proc, lambda: matches(0))
    smoke.click(hwnd, 660, 34)
    smoke.post(hwnd, 0x200, 0, 10 | (90 << 16))
    smoke.wait_for(proc, lambda: matches(1))
    smoke.send_key(hwnd, 35)
    smoke.wait_for(proc, lambda: matches(2))
    smoke.send_key(hwnd, 36)
    smoke.wait_for(proc, lambda: matches(0))
    print("Motion pause, pose selection, End, Home and playhead passed", flush=True)


def exercise(part, root):
    if part in ("hello", "editor", "data", "workspace", "gallery"):
        title = "Lights" if part == "hello" else part.title()
        smoke.exercise(part, "SaltyUI "+title, getattr(smoke, part))
    elif part == "atlas":
        import interaction
        interaction.ROOT = root
        place = interaction.place

        def locate(hwnd):
            def rgb(dc, origin, x, y):
                value = smoke.pixel(hwnd, x, y)
                return value & 255, (value >> 8) & 255, (value >> 16) & 255
            interaction.rgb = rgb
            return place(hwnd)

        interaction.place = locate
        interaction.run()
    elif part == "motion":
        from release.check_demos import motion as playback
        smoke.exercise("motion", "Motion | SaltyUI", playback)
        if not smoke.reduced_motion():
            smoke.exercise("motion", "Motion | SaltyUI", motion)
    elif part == "prism":
        import prism
        smoke.exercise("prism", "Prism | SaltyUI", prism.check)
    elif part == "lifetime":
        import lifetime
        lifetime.ROOT = root
        for early in [True, False]:
            print("Early close" if early else "Resize then close", [lifetime.one(early) for _ in range(6)])
        print("Resize burst during handoff", [lifetime.resize_burst() for _ in range(3)])
        print("In-process multi-window adaptive open/close", lifetime.multi_window_adaptive(8))
    elif part == "pixels":
        sys.path.insert(0, str(ROOT/"tests/premium"))
        from windows import probe, probe_cache
        for target in ("default", "software"):
            for func, exe in [(probe, "paint_probe.exe"), (probe_cache, "cache_probe.exe")]:
                with tempfile.TemporaryDirectory(dir=root) as tmp:
                    func(smoke.BIN/exe, Path(tmp), target)
    elif part == "recovery":
        sys.path.insert(0, str(ROOT/"tests/native"))
        import recovery
        # Reuse the original loss injection and all upgrade checks. The stock
        # verifier compares a desktop pixel. Check the same four switch states
        # with the existing HWND-only verifier on the isolated desktop.
        recovery.ROOT = root
        recovery.verify_switch = smoke.hello
        print("Recovery checks use HWND readback instead of desktop observations", flush=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp)
            recovery.build(stage, Path(shutil.which("blood")))
            recovery.exercise(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts", nargs="+", choices=PARTS, default=list(PARTS))
    parser.add_argument("--reduce", action="store_true", help="Inject system reduction in the staged host")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions required")
    parent = ROOT/"build/private-probe"
    parent.mkdir(parents=True, exist_ok=True)
    apps = dict.fromkeys(app for part in args.parts for app in PARTS[part])
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        root = Path(tmp)
        smoke.BIN = build(root, apps, reduce=args.reduce)
        if args.reduce:
            smoke.reduced_motion = lambda: True
        if "atlas" in apps:
            shutil.copytree(ROOT/"assets/atlas", root/"assets/atlas")
        frames = Frames()
        os.environ["SALTY_PRIVATE_MAP"] = frames.name
        os.environ["SALTY_PRIVATE_MULTI"] = "1"
        for key in ("SALTY_D2D", "SALTY_REDUCED_MOTION", "ATLAS_REDUCED"):
            os.environ.pop(key, None)
        smoke.pixel = frames.pixel
        smoke.visible_pixel = frames.pixel
        failed = []
        for part in args.parts:
            print("Checking", part, flush=True)
            try:
                exercise(part, root)
            except Exception:
                traceback.print_exc()
                failed.append(part)
            finally:
                frames.close()
        if failed:
            raise RuntimeError(f"Failed private checks {failed}")
    print("Private HWND checks passed", args.parts, flush=True)


if __name__ == "__main__":
    main()
