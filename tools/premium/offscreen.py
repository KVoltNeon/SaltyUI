"""Replay Gallery or Atlas into a Direct2D WIC bitmap without starting the desktop host."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAIN = """
pub fn main() -> u8 {
    provide { std.sys.Host, salty.Graphics } {
        let app = panel()
        let p = salty.Packet { width: @W@.0, height: @H@.0 }
        let f = salty.Frame.new(0,0,r(0.0,0.0,p.width,p.height))
        f.focused = true
        let out = salty.Commands.new()
        for i in 0..@N@u64 {
            let now = 1000000000 + i*1000000000/@RATE@
            @STEPS@
            if !salty.paint_sample(app,mut f,p,now) { return 1 }
        }
        0
    }
}
"""
DRIVER = """
pub fn paint_sample<A: Application>(app: A, mut frame: Frame, data: Packet, now: u64, present: bool = true) -> bool needs { Graphics } {
    let input = saved_input(frame)
    layout_at(app,mut frame,data,now,input)
    if resolve_labels(mut frame) {
        restore_input(mut frame,input)
        layout_at(app,mut frame,data,now,input)
    }
    frame.commit()
    !present || frame.scene.present(1,frame.background)
}
"""
STILLS = """
    app.dark = i == 1 || i == 3
    app.compact = i == 3
    app.confirm = i == 4
    app.liked = i == 1
    app.tab = if i == 2 { 12 } else { 11 }
    if i == 3 { app.picker.show() }
    if i == 4 { app.picker.open = false }
    if i == 5 { select_panel(mut app,14) }
    if !salty.paint_sample(app,mut f,p,now-800000000,false) { return 2 }
"""
MOTION = """
    if i == 9 || i == 16 || i == 32 {
        let _ = salty.dispatch(mut app,mut f,salty.Event { kind: .Activate, time_ns: now,
            data: .{ key: f.path(["panel","dark"]) } },mut out)
    }
    if i == 48 { app.liked = true }
    if i == 64 { app.picker.show() }
    if i == 69 || i == 97 {
        let _ = salty.dispatch(mut app,mut f,salty.Event { kind: .KeyDown, time_ns: now,
            data: .{ key: 27 } },mut out)
    }
    if i == 74 { app.picker.show() }
    if i == 110 { app.tab = 12 }
    if i == 116 { app.tab = 11 }
    if i == 135 { app.tab = 12 }
    if i == 154 { app.right = true }
"""
SCROLL = """
    f.set_reduced_motion(true)
    if i > 0 {
        let e = salty.Event { kind: .Wheel, time_ns: now-4000000,
            data: .{ x: 580.0, y: 560.0, delta: if i == 1 { -1.0 } else { 1.0 } } }
        if salty.dispatch(mut app,mut f,e,mut out) != .Redraw { return 2 }
    }
"""
PHOTOS = """
    f.custom_caption = true
    if i == 8 || i == 26 {
        let e = salty.Event { kind: .Wheel, time_ns: now-4000000,
            data: .{ x: 580.0, y: 560.0, delta: if i == 8 { -1.0 } else { 1.0 } } }
        if salty.dispatch(mut app,mut f,e,mut out) != .Redraw { return 2 }
    }
    if i == 44 || i == 65 || i == 77 || i == 85 || i == 102 {
        let key: u64 = if i == 44 { 201 } else if i == 102 { 303 } else { 101 }
        let _ = salty.dispatch(mut app,mut f,salty.Event { kind: .Activate, data: .{ key }, time_ns: now },mut out)
    }
    if i == 72 || i == 128 || i == 182 {
        let _ = salty.dispatch(mut app,mut f,salty.Event { kind: .KeyDown, data: .{ key: 27 }, time_ns: now },mut out)
    }
    if i == 145 { app.reverse = true }
    if i == 165 { app.search.show() }
"""


def replace_region(text, begin, end, body):
    start = text.index(begin)
    return text[:start] + body + "\n" + text[text.index(end, start):]


def stage(tmp, w, h, movie, demo, program=None):
    for d in ("src", "native"):
        shutil.copytree(ROOT/d, tmp/d)
    package = (ROOT/"package.blood").read_text()
    package = replace_region(package, 'c_sources: ["native/window_win.cpp"', "\n        }",
        'c_sources: ["native/render_win.cpp"]\n            libs: ["d2d1", "dwrite", "ole32", "uuid", "windowscodecs"]')
    (tmp/"package.blood").write_text(package, encoding="utf8")
    for unused in ("services_win.cpp", "window_win.cpp"):
        (tmp/"native"/unused).unlink()

    render = tmp/"native/render_win.cpp"
    code = render.read_text(encoding="utf8").replace("ID2D1HwndRenderTarget", "ID2D1RenderTarget")
    code = replace_region(code, "Surface *surface(", "void clearTextCache(",
        "Surface *memorySurface;\nSurface *surface(uint64_t) { return memorySurface; }")
    code = replace_region(code, "// A software-first window", "IDWriteTextFormat *make_font(", "")
    binding = (HERE/"bitmap.cpp.in").read_text(encoding="utf-8-sig")
    code = replace_region(code, "struct EndTarget {", 'extern "C" void sui_render_box(',
                          binding.replace("@WIDTH@", str(w)).replace("@HEIGHT@", str(h)))
    render.write_text(code, encoding="utf8")
    inc = tmp/"native/premium_win.inc"
    premium = inc.read_text(encoding="utf8")
    premium = premium.replace("ImageCache *images(HWND", "ImageCache *cacheSlot;\nImageCache *images(HWND")
    for expr in ("GetPropW(hwnd, imageKey)", "GetPropW((HWND)(uintptr_t)hwnd, imageKey)",
                 "RemovePropW((HWND)(uintptr_t)hwnd, imageKey)"):
        premium = premium.replace(expr, "cacheSlot")
    premium = premium.replace("!SetPropW(hwnd, imageKey, cache)", "!(cacheSlot = cache)")
    if any(call in code+premium for call in ("CreateWindow", "GetPropW(", "SetPropW(", "GetDC(",
                                             "CreateHwndRenderTarget", "ShowWindow", "GetClientRect(")):
        raise ValueError("Unexpected window binding")
    inc.write_text(premium, encoding="utf8")
    with (tmp/"src/app.blood").open("a", encoding="utf8") as app:
        app.write(DRIVER)
    source = (ROOT/f"examples/{demo}.blood").read_text(encoding="utf8").split("pub fn main()")[0]
    frames = 195 if movie else (3 if demo == "atlas" else 6)
    main = MAIN.replace("@W@",str(w)).replace("@H@",str(h)).replace("@N@",str(frames)).replace("@RATE@", "60" if movie else "1")
    steps = MOTION if movie else STILLS
    if demo == "atlas":
        shutil.copytree(ROOT/"assets/atlas",tmp/"assets/atlas")
        main = main.replace("panel()", "browser(false,6)" if movie else "browser(true,60)").replace(",r(0.0", ",box(0.0")
        steps = PHOTOS if movie else SCROLL
    if program is None:
        program = main.replace("@STEPS@", steps)
    (tmp/f"{demo}.blood").write_text(source + program, encoding="utf8")
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=940)
    parser.add_argument("--height", type=int, default=700)
    parser.add_argument("--movie", action="store_true")
    parser.add_argument("--atlas", action="store_true", help="Render the fixed 1200 by 800 photo scene")
    args = parser.parse_args()
    w, h = (1200,800) if args.atlas else (args.width,args.height)
    demo = "atlas" if args.atlas else "gallery"
    if os.name != "nt" or min(w,h) < 300 or max(w,h) > 2048 or w%2 or h%2:
        parser.error("Use Windows and even dimensions in 300..2048")
    compiler = shutil.which("blood")
    ffmpeg = shutil.which("ffmpeg")
    if not compiler or not ffmpeg:
        parser.error("BLOOD 0.0.25 and FFmpeg required")
    out = ROOT/"build/offscreen"
    out.mkdir(exist_ok=True, parents=True)
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB",None)
    with tempfile.TemporaryDirectory(dir=ROOT/"build",prefix="bitmap-") as tmp:
        path = Path(tmp)
        frames = stage(path,w,h,args.movie,demo)
        exe = path/"bitmap.exe"
        subprocess.run([compiler,"build",f"salty.{demo}.main","--release","-o",exe.name],cwd=path,env=env,check=True)
        subprocess.run([exe], cwd=path, timeout=30, check=True)
        raw = path/"frames.bgra"
        if raw.stat().st_size != w*h*4*frames:
            raise ValueError("Incomplete frame stream")
        if args.atlas and not args.movie:
            with raw.open("rb") as stream:
                samples = []
                for index in range(frames):
                    stream.seek(4*((h*index+656)*w+580))
                    samples.append(tuple(stream.read(3)[::-1]))
            if samples[0] != samples[2] or samples[1] != (247,247,242) or samples[0] == samples[1]:
                raise ValueError(f"Atlas wheel marker mismatch: {samples}")
            print("Atlas wheel marker",samples)
        prefix = out/f"{demo}-{w}x{h}"
        output = (["-pix_fmt","yuv420p","-crf","16","-preset","fast","-movflags","+faststart",f"{prefix}.mp4"]
                  if args.movie else [f"{prefix}-%d.png"])
        subprocess.run([ffmpeg,"-nostdin","-loglevel","error","-y","-f","rawvideo","-pixel_format",
                        "bgra","-s",f"{w}x{h}","-r","60","-i",raw,*output],check=True)
        print(prefix, frames, "offscreen frames")


if __name__ == "__main__":
    main()
