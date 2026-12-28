"""Sample one real-time nine-second cycle of the native Motion client."""

import argparse
import ctypes as c
import gzip
import os
import shutil
import struct
import subprocess
import time

from atlas import OUT, ROOT, checked, gdi, post, rect, send_key, user, verify, wait_for, windows

W, H = 840, 480
FPS, COUNT = 30, 270
SOURCE = OUT / "motion.bgra.gz"


def record():
    env = os.environ.copy()
    env.pop("SALTY_D2D", None)
    proc = subprocess.Popen([str(ROOT / "build/motion.exe")], cwd=ROOT, env=env,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    dc = memory = bitmap = old = None
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("Motion | SaltyUI"))
        if user.GetDpiForWindow(hwnd) != 96 or rect(hwnd) != (W, H):
            raise RuntimeError("Motion requires an 840 by 480 client at 96 DPI")
        checked(user.SetWindowPos(hwnd, -1, 40, 40, 0, 0, 0x01 | 0x10 | 0x40))
        dc = checked(user.GetDC(hwnd))
        memory = checked(gdi.CreateCompatibleDC(dc))
        info = c.create_string_buffer(struct.pack("<IiiHH24x", 40, W, -H, 1, 32))
        data = c.c_void_p()
        bitmap = checked(gdi.CreateDIBSection(dc, info, 0, c.byref(data), None, 0))
        old = checked(gdi.SelectObject(memory, bitmap))

        def read():
            if proc.poll() is not None or rect(hwnd) != (W, H):
                raise RuntimeError("Motion closed or changed size while recording")
            checked(gdi.BitBlt(memory, 0, 0, W, H, dc, 0, 0, 0x00CC0020))
            checked(gdi.GdiFlush())

        def position():
            read()
            row = c.string_at(data.value + 4 * (442 * W + 120), 520 * 4)
            # Native playhead, measured in the filled violet timeline.
            return 120 + row.rfind(bytes.fromhex("e34b59")) // 4

        # Let Direct2D settle before restarting the application clock. Home
        # restarts Ribbon without leaving focus on a transport control.
        wait_for(proc, lambda: position() > 154)
        send_key(hwnd, 36)
        wait_for(proc, lambda: 128 <= position() <= 135)
        start = time.perf_counter()
        previous = None
        pending = OUT / "motion.pending.gz"
        with gzip.open(pending, "wb", compresslevel=1) as dest:
            for i in range(COUNT):
                if i:
                    deadline = start + i / FPS
                    time.sleep(max(0, deadline - time.perf_counter()))
                    read()
                    if time.perf_counter() - deadline > 1 / FPS:
                        raise RuntimeError(f"Capture missed a frame interval at {i}")
                pixels = c.string_at(data, W * H * 4)
                # A client paint can arrive just after the scheduled sample.
                # Allow a short retry without moving any subsequent deadlines.
                while previous == pixels and time.perf_counter() < start + (i + 0.5) / FPS:
                    time.sleep(0.002)
                    read()
                    pixels = c.string_at(data, W * H * 4)
                if previous == pixels:
                    raise RuntimeError(f"Duplicate native pose at {i}")
                dest.write(pixels)
                previous = pixels
        post(hwnd, 0x10)
        if proc.wait(timeout=4):
            raise RuntimeError(f"Motion exited with {proc.returncode}")
        pending.replace(SOURCE)
    finally:
        if old:
            gdi.SelectObject(memory, old)
        if bitmap:
            gdi.DeleteObject(bitmap)
        if memory:
            gdi.DeleteDC(memory)
        if dc:
            user.ReleaseDC(hwnd, dc)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
    print("Motion closed", COUNT, "captured frames", flush=True)


def encode():
    opts = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "bgra",
            "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "pipe:0"]
    with gzip.open(SOURCE, "rb") as source:
        samples = []
        for i in range(COUNT):
            frame = source.read(W * H * 4)
            if len(frame) != W * H * 4:
                raise RuntimeError("Incomplete native recording")
            if i % 10 == 0:
                samples.append(frame)
    subprocess.run([*opts, "-vf", "palettegen,format=rgba", "-frames:v", "1",
                    "-f", "rawvideo", "-pix_fmt", "rgba", "motion.rgba"],
                   input=b"".join(samples), cwd=OUT, check=True)
    args = [*opts, "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", "16x16",
            "-framerate", str(FPS), "-i", "motion.rgba", "-filter_complex",
            "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", "-final_delay", "3",
            "motion.gif"]
    with subprocess.Popen(args, stdin=subprocess.PIPE, cwd=OUT) as ffmpeg:
        with gzip.open(SOURCE, "rb") as source, ffmpeg.stdin as dest:
            shutil.copyfileobj(source, dest)
        if ffmpeg.wait():
            raise RuntimeError("FFmpeg encoding failed")
    verify("motion.gif", W, H, COUNT, 900)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encode-only", action="store_true", help="Use the saved BGRA capture")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.encode_only:
        record()
    encode()
