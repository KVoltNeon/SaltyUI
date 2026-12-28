"""Record the normal Atlas executable into build/showcase using client pixels."""

import argparse
import ctypes as c
from itertools import groupby
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "premium"))
from compare import ClientFrame, LIME, PAPER, ROOT, checked, gdi, place, user
from capture import chunk
from windows_smoke import click, post, rect, send_key, wait_for, windows

OUT = ROOT / "build/showcase"
W, H = 1200, 800


def record():
    env = os.environ.copy()
    env.pop("ATLAS_REDUCED", None)
    env.pop("SALTY_D2D", None)
    proc = subprocess.Popen([str(ROOT / "build/gui/atlas.exe")], cwd=ROOT, env=env)
    dc = frame = None
    shots = []
    try:
        hwnd = wait_for(proc, lambda: windows(proc.pid).get("Atlas | SaltyUI"))
        place(hwnd)
        dc = checked(user.GetDC(hwnd))
        frame = ClientFrame(dc)

        def read():
            if proc.poll() is not None or rect(hwnd) != (W, H):
                raise RuntimeError("Atlas closed or its client size changed")
            checked(gdi.BitBlt(frame.memory, 0, 0, W, H, dc, 0, 0, 0x00CC0020))
            checked(gdi.GdiFlush())

        def until(label, condition):
            def ready():
                read()
                return condition(frame.sample)
            try:
                wait_for(proc, ready, timeout=3)
            except TimeoutError as exc:
                raise RuntimeError(f"Atlas did not reach {label}") from exc

        def save(label, delay):
            data = c.string_at(frame.pixels, W * H * 4)
            if shots and shots[-1][2] == data:
                shots[-1][1] += delay
            else:
                shots.append([label, delay, data])

        def hold(label, delay):
            time.sleep(0.08)
            read()
            save(label, delay)

        def animate(label, action):
            start = time.perf_counter()
            action()
            before = len(shots)
            for milliseconds in range(25, 226, 25):
                time.sleep(max(0, start + milliseconds / 1000 - time.perf_counter()))
                read()
                save(label, 4)
            print(label, len(shots) - before, "distinct frames", flush=True)
            if len(shots) - before < 3:
                raise RuntimeError(f"Too few native frames for {label}")

        def hover(x, y):
            post(hwnd, 0x200, 0, x | (y << 16))

        def press(x, y):
            hover(x, y)
            click(hwnd, x, y)

        def cool(color):
            return color[2] > color[0] + 12

        def warm(color):
            return color[0] > color[2] + 25

        until("Discover", lambda p: p(10, 35) == PAPER and warm(p(850, 194))
              and cool(p(231, 584)) and warm(p(580, 656)) and cool(p(897, 580)))
        time.sleep(0.45)
        hold("discover", 130)
        home = frame.sample(580, 656)
        animate("scroll-down", lambda: press(148, 310))
        until("six photographs", lambda p: p(580, 372) == home)
        hold("collection", 62)
        press(367, 225)
        until("heart", lambda p: p(354, 225) == LIME)
        hold("saved", 60)
        animate("preview", lambda: press(217, 305))
        until("Still water", lambda p: cool(p(306, 320)) and p(10, 400)[0] < 90)
        hold("still-water", 104)
        send_key(hwnd, 39)
        until("Monolith", lambda p: warm(p(306, 320)))
        hold("monolith", 99)
        send_key(hwnd, 39)
        until("Wild coast", lambda p: cool(p(306, 320)))
        hold("wild-coast", 106)
        send_key(hwnd, 27)
        until("return", lambda p: p(10, 400) == PAPER)
        press(367, 225)
        until("clear heart", lambda p: p(354, 225) != LIME)
        hold("return", 45)
        press(920, 36)
        until("dark mode", lambda p: p(10, 35) == (20, 24, 23))
        hold("dark", 68)
        animate("scroll-up", lambda: send_key(hwnd, 36))
        until("home", lambda p: p(580, 656) == home)
        hold("dark-discover", 113)
        post(hwnd, 0x10)
        if proc.wait(timeout=4):
            raise RuntimeError(f"Atlas exited with {proc.returncode}")
    finally:
        if frame:
            frame.close()
        if dc:
            user.ReleaseDC(hwnd, dc)
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
    print("Atlas closed", flush=True)
    return shots


def write_frames(shots):
    header = W.to_bytes(4, "big") + H.to_bytes(4, "big") + bytes([8, 2, 0, 0, 0])
    frames = []
    for i, (label, delay, bgra) in enumerate(shots):
        rgb = bytearray(W * H * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
        stride = W * 3
        rows = b"".join(b"\0" + rgb[p:p + stride] for p in range(0, len(rgb), stride))
        name = f"atlas-{i:02d}.png"
        (OUT / name).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                                 + chunk(b"IDAT", zlib.compress(rows, 1)) + chunk(b"IEND", b""))
        frames.append(dict(file=name, step=label, centiseconds=delay))
    (OUT / "frames.json").write_text(json.dumps(frames, indent=2), encoding="utf8")


def manifest(name, shots):
    rows = ["ffconcat version 1.0"]
    for shot in shots:
        rows += [f"file {shot['file']}", "option framerate 100",
                 f"duration {shot['centiseconds'] / 100:.2f}"]
    (OUT / name).write_text("\n".join(rows) + "\n", encoding="ascii")


def encode():
    raw = json.loads((OUT / "frames.json").read_text(encoding="utf8"))
    if any(shot["file"] != f"atlas-{i:02d}.png" for i, shot in enumerate(raw)):
        raise ValueError("Expected numbered Atlas client captures")
    # Preserve the start of each move. Merge the nearly settled samples into
    # their neighbors, keeping the elapsed GIF time and the exact final pose.
    shots = []
    for step, group in groupby(raw, key=lambda shot: shot["step"]):
        part = list(group)
        skip = set()
        if len(part) >= 8:
            skip.add(len(part) - 2)
            if step == "preview":
                skip.update([len(part) - 3, len(part) - 5])
        for i, shot in enumerate(part):
            if i in skip:
                shots[-1]["centiseconds"] += shot["centiseconds"]
            else:
                shots.append(shot.copy())

    # Weight the two opening landscapes to retain the dunes' subtle gradients.
    # Leave six palette entries for UI colors too small to influence the photos.
    stills = [shot for shot in shots if shot["centiseconds"] >= 40]
    if len(stills) != 9:
        raise RuntimeError("Expected nine settled Atlas views")
    anchors = [stills[0]] * 5 + stills[2:6] + [stills[7]] + [stills[-1]] * 4
    manifest("atlas-palette.txt", anchors)
    manifest("atlas.txt", shots)
    ffmpeg = ["ffmpeg", "-v", "error", "-y", "-safe", "0", "-f", "concat", "-i"]
    scale = "scale=900:600:flags=lanczos"
    palette = subprocess.run([
        *ffmpeg, "atlas-palette.txt", "-vf", f"{scale},palettegen=max_colors=250,format=rgba",
        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "pipe:1",
    ], cwd=OUT, stdout=subprocess.PIPE, check=True).stdout
    if len(palette) != 1024 or palette[-1] != 0:
        raise RuntimeError("Expected a 256 entry RGBA palette with transparency")
    tones = bytes.fromhex("d6f86aff f7f7f2ff 181c19ff 141817ff ffffffff 1c2420ff")
    palette = palette[:249*4] + tones + palette[-4:]
    subprocess.run([
        *ffmpeg, "atlas.txt", "-f", "rawvideo", "-pixel_format", "rgba", "-video_size", "16x16",
        "-framerate", "100", "-i", "pipe:0", "-filter_complex",
        f"[0:v]{scale}[pixels];[pixels][1:v]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
        "-fps_mode", "passthrough", "-loop", "0", "-final_delay", str(shots[-1]["centiseconds"]),
        "atlas.gif",
    ], input=palette, cwd=OUT, check=True)
    verify("atlas.gif", 900, 600, len(shots), sum(item["centiseconds"] for item in shots))


def verify(name, width, height, count, centiseconds):
    result = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
        "stream=width,height,nb_read_frames,duration", "-of", "json", name,
    ], cwd=OUT, stdout=subprocess.PIPE, check=True)
    stream = json.loads(result.stdout)["streams"][0]
    size = (stream["width"], stream["height"])
    actual = round(100 * float(stream["duration"]))
    if (size, int(stream["nb_read_frames"]), actual) != ((width, height), count, centiseconds):
        raise RuntimeError(f"Unexpected GIF properties {stream}")
    path = OUT / name
    if b"NETSCAPE2.0\x03\x01\x00\x00\x00" not in path.read_bytes()[:1024]:
        raise RuntimeError("Missing infinite-loop extension")
    print(path, size, count, "frames", actual / 100, "seconds", path.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encode-only", action="store_true", help="Reuse build/showcase/frames.json and PNGs")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.encode_only:
        write_frames(record())
    encode()
