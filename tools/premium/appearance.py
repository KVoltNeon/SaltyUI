"""Check semantic snapshots and render the review set to a memory bitmap, without a desktop host."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from offscreen import HERE, MOTION, PHOTOS, ROOT, stage

OUT = ROOT / "docs/screens/030/release"
WIDTHS = (360, 768, 1280)
SURFACE = (1280, 800)
FRAME_BYTES = SURFACE[0] * SURFACE[1] * 4
POSES = ("light", "dark", "picker", "empty", "motion", "rest", "reduced")
FRAMES = 195
CHECK = """
pub fn valid_capture(f: Frame) -> bool {
    if !f.scene.is_balanced() || f.access.len() == 0 || f.focus == 0 { return false }
    let focused = 0u64
    for node in f.access.entries {
        if !(node.x >= 0.0 && node.y >= 0.0 && node.width > 0.0 && node.height > 0.0 &&
            node.x+node.width <= f.bounds.w+0.001 && node.y+node.height <= f.bounds.h+0.001) { return false }
        if (node.state & 1) != 0 {
            if node.key != f.focus || (node.state & 2) != 0 { return false }
            focused += 1
        }
        if (node.state & 2) != 0 && (f.access.actionable(node.key) || f.target_bounds(node.key).is_some()) {
            return false
        }
    }
    focused == 1 && f.target_bounds(f.focus).is_some()
}
"""
GALLERY = dict(
    APP="panel()", PICKER="picker", FIELD=21, TRIGGER=20, ACTION=81, HALF=325000000, STEPS=MOTION,
    SETUP="""
        app.compact = pose == 1
        app.liked = pose == 1
        if pose >= 4 { app.tab = 12 }
        f.focus = if pose >= 4 { 81 } else { 30 }
    """,
    VERIFY="""
        if pose < 2 && f.focus != 30 { return 21 }
        if pose == 2 {
            let .Some(export) = f.access.entry(506) else { return 22 }
            if (export.state & 2) == 0 { return 22 }
        }
        if pose >= 4 && (!app.right || f.focus != 81) { return 23 }
    """,
)
ATLAS = dict(
    APP="browser(false,6)", PICKER="search", FIELD=9, TRIGGER=8, ACTION=100, HALF=130000000, STEPS=PHOTOS,
    SETUP="""
        f.custom_caption = true
        f.focus = if pose == 1 { 13 } else if pose >= 4 { 100 } else { 8 }
        app.likes[0] = pose == 1
    """,
    VERIFY="""
        if pose < 2 && f.focus != (if pose == 1 { 13 } else { 8 }) { return 21 }
        if pose == 2 && (!f.access.contains(501) || !f.access.contains(506)) { return 22 }
        if pose >= 4 && (app.detail != 1 || f.focus != 302 || f.access.contains(100)) { return 23 }
    """,
)


def program(demo, frames):
    text = (HERE / "appearance.blood.in").read_text(encoding="utf8")
    values = GALLERY if demo == "gallery" else ATLAS
    for token, value in {**values, "FRAMES": frames}.items():
        text = text.replace(f"@{token}@", str(value))
    return text


def encode(ffmpeg, raw, offset, frames, destination, options):
    subprocess.run([
        ffmpeg, "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pixel_format", "bgra",
        "-s", "%dx%d" % SURFACE, "-r", "60", "-skip_initial_bytes", str(offset * FRAME_BYTES),
        "-i", raw, "-frames:v", str(frames), "-threads", "4", *options, destination,
    ], check=True)


def export(ffmpeg, raw, demo, frames, tmp):
    expected = len(WIDTHS) * len(POSES) + frames * 2
    if raw.stat().st_size != FRAME_BYTES * expected:
        raise ValueError("Incomplete bitmap stream")
    with raw.open("rb") as stream:
        for i, width in enumerate(WIDTHS):
            start = i * len(POSES)
            stream.seek((start + POSES.index("motion")) * FRAME_BYTES)
            motion, rest, reduced = [stream.read(FRAME_BYTES) for _ in range(3)]
            if rest != reduced or motion == rest:
                raise ValueError(f"{demo} at {width}: wrong midpoint or reduced endpoint")
            encode(ffmpeg, raw, start, len(POSES), tmp / f"still-{width}-%d.png",
                   ["-vf", f"crop={width}:800:0:0,format=rgb24", "-compression_level", "8"])
            for index, pose in enumerate(POSES, 1):
                if pose != "rest":
                    (tmp / f"still-{width}-{index}.png").replace(OUT / f"{demo}-{width}-{pose}.png")
            print(f"{demo} at {width}: distinct midpoint, byte-identical normal rest and reduced endpoint")
    if frames:
        for index, mode in enumerate(("normal", "reduced")):
            offset = len(WIDTHS) * len(POSES) + index * frames
            encode(ffmpeg, raw, offset, frames, OUT / f"{demo}-{mode}.mp4",
                   ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "fast", "-movflags", "+faststart"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", choices=("gallery", "atlas"))
    parser.add_argument("--stills-only", action="store_true")
    args = parser.parse_args()
    compiler, ffmpeg = shutil.which("blood"), shutil.which("ffmpeg")
    if os.name != "nt" or not compiler or not ffmpeg:
        parser.error("Requires Windows, BLOOD 0.0.26 and FFmpeg")
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB", None)
    OUT.mkdir(exist_ok=True, parents=True)
    (ROOT / "build").mkdir(exist_ok=True)
    frames = 0 if args.stills_only else FRAMES
    for demo in ([args.demo] if args.demo else ["gallery", "atlas"]):
        with tempfile.TemporaryDirectory(dir=ROOT / "build", prefix="appearance-") as tmp:
            path = Path(tmp)
            stage(path, *SURFACE, True, demo, program(demo, frames))
            with (path / "src/app.blood").open("a", encoding="utf8") as app:
                app.write(CHECK)
            exe = path / "bitmap.exe"
            subprocess.run([compiler, "build", f"salty.{demo}.main", "--release", "-o", exe.name],
                           cwd=path, env=env, check=True)
            raw = path / "frames.bgra"
            result = subprocess.run([exe], cwd=path, timeout=120)
            if result.returncode:
                rendered = raw.stat().st_size // FRAME_BYTES if raw.exists() else 0
                raise ValueError(f"{demo}: capture check {result.returncode} after {rendered} frames")
            export(ffmpeg, raw, demo, frames, path)


if __name__ == "__main__":
    main()
