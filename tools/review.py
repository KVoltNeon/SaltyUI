"""Capture only SaltyUI demo client pixels. Run serially on Windows at 96 DPI."""
import argparse
from contextlib import contextmanager
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import struct
import subprocess
import time

from capture import capture, gdi
from windows_smoke import ROOT, click, pixel, post, rect, send_key, user, wait_for, windows

OUT = ROOT / "build/review"
BASE = ROOT.parent / "SaltyUI-references/salty-020/build"
TITLES = {"atlas": "Atlas | SaltyUI", "gallery": "SaltyUI Gallery",
          "workspace": "SaltyUI Workspace", "editor": "SaltyUI Editor",
          "motion": "Motion | SaltyUI", "prism": "Prism | SaltyUI",
          "hello": "SaltyUI Lights", "data": "SaltyUI Data", "starter": "Photo counter"}
user.GetWindowRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]


def fit(hwnd, width, height):
    size = w.RECT()
    if not user.GetWindowRect(hwnd, c.byref(size)):
        raise c.WinError()
    old_w, old_h = rect(hwnd)
    if not user.SetWindowPos(hwnd, -1, 40, 40, width + size.right - size.left - old_w,
                             height + size.bottom - size.top - old_h, 0x10 | 0x40):
        raise c.WinError()
    post(hwnd, 0x200, 0, 4 | (4 << 16))
    time.sleep(.45)
    assert rect(hwnd) == (width, height), rect(hwnd)


@contextmanager
def demo(name, *, before=False, reduced=False, exe=None, extra=None, stdout=None, cwd=ROOT):
    env = os.environ.copy()
    for key in ("SALTY_D2D", "ATLAS_REDUCED", "SALTY_REDUCED_MOTION"):
        env.pop(key, None)
    if reduced:
        env["SALTY_REDUCED_MOTION"] = "1"
    if extra:
        env.update(extra)
    if not exe:
        exe = BASE / (name + "-gui.exe") if before else ROOT / "build/gui" / (name + ".exe")
    proc = subprocess.Popen([str(exe)], cwd=cwd, env=env, stdout=stdout, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get(TITLES[name]))
        if user.GetDpiForWindow(hwnd) != 96:
            raise RuntimeError("Requires 96 DPI")
        time.sleep(.3)
        fit(hwnd, *rect(hwnd))
        yield proc, hwnd
        for h in windows(proc.pid).values():
            post(h, 0x10)
        if proc.wait(5):
            raise RuntimeError(f"Demo exit code {proc.returncode}")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(5)


def stills(names, before):
    for name in names:
        with demo(name, before=before) as (proc, hwnd):
            capture(proc, hwnd, f"review/{name}-{'before' if before else 'after'}")



def starter(exe):
    """Check the offline release consumer, including a mid-entry cancellation."""
    exe = exe.resolve()
    with demo("starter", exe=exe, cwd=exe.parent) as (proc, hwnd):
        capture(proc, hwnd, "review/starter-initial")
        light = pixel(hwnd, 5, 5)
        for expected_light in (False, True, False):
            click(hwnd, 144, 38)
            wait_for(proc, lambda: (pixel(hwnd, 5, 5) == light) == expected_light)
            time.sleep(.065)
        time.sleep(.4)
        panel = pixel(hwnd, 40, 149)
        click(hwnd, 100, 97)
        wait_for(proc, lambda: pixel(hwnd, 40, 149) != panel)
        time.sleep(.05)
        send_key(hwnd, 27)
        wait_for(proc, lambda: pixel(hwnd, 40, 149) == panel)
        time.sleep(.2)
        click(hwnd, 100, 97)
        for ch in "coast":
            post(hwnd, 0x102, ord(ch))
        time.sleep(.35)
        capture(proc, hwnd, "review/starter-search")
        send_key(hwnd, 13)
        wait_for(proc, lambda: pixel(hwnd, 40, 149) == panel)
        time.sleep(.25)
        capture(proc, hwnd, "review/starter-selected")
        fit(hwnd, 300, 440)
        capture(proc, hwnd, "review/starter-narrow")


def matrix():
    for name in ("gallery", "editor", "workspace", "atlas"):
        with demo(name) as (proc, hwnd):
            for width in (360, 768, 1280):
                fit(hwnd, width, 800)
                capture(proc, hwnd, f"review/{name}-{width}")
                if name == "atlas":
                    x = 165 if width == 360 else width-280
                    click(hwnd, x, 36)
                    time.sleep(.3)
                    capture(proc, hwnd, f"review/atlas-{width}-dark")
                    click(hwnd, x, 36)
                    time.sleep(.3)
                if name == "gallery":
                    click(hwnd, 65, 301)
                    time.sleep(.35)
                    capture(proc, hwnd, f"review/gallery-{width}-dark")
                    click(hwnd, 65, 301)
                    time.sleep(.35)
                    click(hwnd, min(width-38, width//2+495), 180)
                    time.sleep(.35)
                    for ch in "none":
                        post(hwnd, 0x102, ord(ch))
                    time.sleep(.2)
                    capture(proc, hwnd, f"review/gallery-{width}-empty")
                    empty = OUT / f"gallery-{width}-empty.png"
                    if empty.read_bytes() == (OUT / f"gallery-{width}.png").read_bytes():
                        raise RuntimeError(f"Search missed at {width} DIPs")
                    send_key(hwnd, 27)
                    time.sleep(.25)
                    if width == 360:
                        send_key(hwnd, 34)
                        time.sleep(.3)
                        capture(proc, hwnd, "review/gallery-360-lower")
                        send_key(hwnd, 33)
                        time.sleep(.3)
            if name == "atlas":
                click(hwnd, 950, 36)
                time.sleep(.35)
                capture(proc, hwnd, "review/atlas-picker")
                send_key(hwnd, 27)
                time.sleep(.3)
                click(hwnd, 196, 588)
                time.sleep(.45)
                capture(proc, hwnd, "review/atlas-preview")
            if name == "gallery":
                click(hwnd, 268, 181)
                time.sleep(.3)
                capture(proc, hwnd, "review/gallery-motion")
                click(hwnd, 365, 181)
                time.sleep(.5)
                capture(proc, hwnd, "review/gallery-list")


# Seconds from the start of the sample, then a click or a virtual key.
ACTIONS = {
    "gallery": [(0.28, 590, 552), (0.49, 590, 552), (.95, 590, 552),
                (1.60, 61, 301), (1.94, 61, 344), (2.40, 186, 178),
                (2.82, 93, 560), (3.60, 85, 180), (3.99, 804, 182),
                (4.42, 40), (4.68, 40), (4.99, 13), (5.32, 848, 548)],
    "atlas": [(0.27, 367, 509), (.71, 232, 580), (.86, 27), (1.26, 232, 580),
              (1.84, 39), (2.27, 37), (2.74, 27), (3.17, 1102, 435), (3.48, 40),
              (3.72, 13), (4.12, 1102, 435), (4.39, 38), (4.58, 13),
              (5.03, 872, 36), (5.44, 27)],
}


def action(hwnd, args):
    if len(args) == 2:
        click(hwnd, *args)
    else:
        send_key(hwnd, args[0])


def record(name, reduced):
    fps = 30
    with demo(name, reduced=reduced) as (proc, hwnd):
        width, height = rect(hwnd)
        filename = OUT / f"{name}-{'reduced' if reduced else 'normal'}.mp4"
        capture(proc, hwnd, f"review/{filename.stem}")
        info = c.create_string_buffer(struct.pack("<IiiHH24x", 40, width, -height, 1, 32))
        data = c.c_void_p()
        dc = user.GetDC(hwnd)
        mem = gdi.CreateCompatibleDC(dc)
        bitmap = gdi.CreateDIBSection(dc, info, 0, c.byref(data), None, 0)
        old = gdi.SelectObject(mem, bitmap)
        events = list(ACTIONS[name])
        try:
            cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "bgra",
                   "-video_size", f"{width}x{height}", "-framerate", str(fps), "-i", "pipe:0",
                   "-c:v", "libx264", "-preset", "veryfast", "-threads", "3", "-crf", "15",
                   "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(filename)]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
                with encoder.stdin as dest:
                    start = time.perf_counter()
                    for i in range(fps*6):
                        time.sleep(max(0, start + i/fps - time.perf_counter()))
                        while events and events[0][0] <= i/fps:
                            action(hwnd, events.pop(0)[1:])
                        if proc.poll() is not None or not gdi.BitBlt(mem, 0, 0, width, height, dc, 0, 0, 0xCC0020):
                            raise RuntimeError("Demo closed or BitBlt failed")
                        gdi.GdiFlush()
                        dest.write(c.string_at(data, width*height*4))
                if encoder.wait():
                    raise RuntimeError("Recording failed")
            subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,nb_frames,duration",
                            str(filename)], check=True)
        finally:
            gdi.SelectObject(mem, old)
            gdi.DeleteObject(bitmap)
            gdi.DeleteDC(mem)
            user.ReleaseDC(hwnd, dc)



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", action="store_true")
    parser.add_argument("names", nargs="*", default=["gallery", "atlas", "workspace", "editor"])
    parser.add_argument("--matrix", action="store_true")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--starter", type=Path)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.starter:
        starter(args.starter)
    elif args.matrix:
        matrix()
    elif args.record:
        for name in ACTIONS:
            for reduced in (False, True):
                record(name, reduced)
    else:
        stills(args.names, args.before)
