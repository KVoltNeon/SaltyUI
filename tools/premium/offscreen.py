"""Replay a BLOOD application into a Direct2D WIC bitmap without starting the desktop host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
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
    draw_measured(app,mut frame,data,now)
    !present || present_frame(mut frame,1)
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


def stage_renderer(tmp, w, h):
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


def stage(tmp, w, h, movie, demo, program=None):
    stage_renderer(tmp, w, h)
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


def scene_events(clicks, keys, times, width, height):
    events = []
    for ms, x, y in clicks:
        if ms not in times[1:] or not (0 <= x < width and 0 <= y < height):
            raise ValueError("Clicks need a sample after the initial paint and a point in the viewport")
        events.append(f"""
            if ms == {ms} {{
                if frame.hit({x}.0,{y}.0) == 0 {{ return 3 }}
                let mouse = salty.Packet {{ key: 1, x: {x}.0, y: {y}.0 }}
                for kind in [salty.Kind.Down, salty.Kind.Up] {{
                    let event = salty.Event {{ kind, data: mouse, time_ns: now }}
                    if salty.dispatch(mut app,mut frame,event,mut out) == .Close {{ return 4 }}
                }}
            }}""")
    for ms, key in keys:
        if ms not in times[1:] or not 1 <= key <= 254:
            raise ValueError("Keys need a sample after the initial paint and a virtual key from 1 to 254")
        events.append(f"""
            if ms == {ms} {{
                for kind in [salty.Kind.KeyDown, salty.Kind.KeyUp] {{
                    let event = salty.Event {{ kind, data: .{{ key: {key} }}, time_ns: now }}
                    if salty.dispatch(mut app,mut frame,event,mut out) == .Close {{ return 4 }}
                }}
            }}""")
    return "".join(events)


def stage_scene(tmp, args):
    source = args.app.read_text(encoding="utf-8-sig")
    namespace = re.search(r"^namespace ([\w.]+)\s*$", source, re.MULTILINE)
    if not namespace:
        raise ValueError("Expected a BLOOD namespace in the scene source")
    entry = namespace[1]
    package = entry.split(".")[0]
    if package == "salty":
        stage_renderer(tmp, args.width, args.height)
        client = tmp
        if args.app.resolve() == (ROOT/'examples/library.blood').resolve():
            shutil.copytree(ROOT/'assets/atlas', tmp/'assets/atlas')
        if args.app.resolve() == (ROOT/'examples/sona.blood').resolve():
            shutil.copytree(ROOT/'assets/sona', tmp/'assets/sona')
            shutil.copy2(ROOT/'examples/sona_catalog.blood', tmp/'sona_catalog.blood')
    else:
        # Use the same isolated path dependency and capabilities as a downstream
        # consumer. Only the scratch copy links the memory renderer.
        stage_renderer(tmp/"salty", args.width, args.height)
        client = tmp/package
        client.mkdir()
        templates = ROOT/"tests/consumer"
        workspace = (templates/"workspace.blood.in").read_text(encoding="utf8")
        manifest = (templates/"package.blood.in").read_text(encoding="utf8")
        manifest = manifest.replace('"desk"', f'"{package}"').replace('"desk.main"', f'"{entry}.main"')
        manifest = manifest.replace("caps: [.Fs]", "caps: [.Fs, .Stdio]", 1)
        (tmp/"workspace.blood").write_text(workspace.replace('"desk"', f'"{package}"'), encoding="utf8")
        (client/"package.blood").write_text(manifest, encoding="utf8")
        for path in args.app.parent.glob("*.blood"):
            if path != args.app and path.name != "package.blood":
                shutil.copy2(path, client/path.name)

    if args.assets:
        shutil.copytree(args.assets, tmp/"assets", dirs_exist_ok=True)
    events = scene_events(args.click, args.key, args.times_ms, args.width, args.height)
    driver = (HERE/"scene.blood.in").read_text(encoding="utf8")
    if args.app.resolve() == (ROOT/'examples/sona.blood').resolve():
        driver = driver.replace("let app = @FACTORY@", """
        if !salty.install_font("assets/sona/InterVariable.ttf",-0.14,24.0,-0.022) { return 5 }
        let app = @FACTORY@""")
    driver = (driver.replace("@FACTORY@", args.factory)
              .replace("@WIDTH@", str(args.width)).replace("@HEIGHT@", str(args.height))
              .replace("@REDUCED@", str(args.reduced).lower())
              .replace("@TIMES@", ",".join(f"{ms}u64" for ms in args.times_ms))
              .replace("@EVENTS@", events))
    # Preserve helpers and tests that follow the normal desktop entry.
    source = re.sub(r"^pub fn main\(\)", "priv fn original_desktop_main()", source, flags=re.MULTILINE)
    (client/args.app.name.removesuffix(".in")).write_text(source + driver, encoding="utf8")
    return f"{entry}.main"


def _layout_steps(frames):
    """Mark both steps around an intermediate pose when layout supplies each target."""
    steps = set()
    for i in range(1, len(frames)-1):
        window = frames[i-1:i+2]
        if any(len(matches) != 1 for matches in window):
            continue
        nodes = [matches[0] for matches in window]
        if any(n["key"] != nodes[0]["key"] or n["bounds"] != n["target"] for n in nodes):
            continue
        if any(a+0.01 < b < c-0.01 or c+0.01 < b < a-0.01
               for a, b, c in zip(*(n["bounds"] for n in nodes), strict=True)):
            steps.update((i, i+1))
    return steps


def motion_issues(samples, watch, max_step, allow_snap, allow_overshoot):
    """Check one stable identity at the supplied times, in DIPs."""
    issues = []
    previous = start = None
    key = None
    moved = False
    frames = [[node for node in sample["tree"]["nodes"]
               if watch == node["key"] or watch == node["name"]] for sample in samples]
    layout_steps = _layout_steps(frames)
    for i, (sample, matches) in enumerate(zip(samples, frames, strict=True)):
        time = sample["ms"]
        layout_moved = False

        def issue(reason):
            issues.append({"control": watch, "ms": time, "reason": reason})

        if len(matches) != 1:
            issue("missing" if not matches else "ambiguous")
            previous = None
            continue
        node = matches[0]
        if key is not None and node["key"] != key:
            issue("identity changed")
        key = node["key"]
        bounds, target = node["bounds"], node["target"]
        x, y, w, h = bounds
        left, top, width, height = node["clip"]
        if (not node["visible"] or min(w,h) <= 0 or x < left-0.01 or y < top-0.01 or
                x+w > left+width+0.01 or y+h > top+height+0.01):
            issue("hidden or clipped")
        if previous is not None:
            before = previous["bounds"]
            if previous["target"] != target:
                start = before
            step = max(abs(x-y) for x, y in zip(bounds, before, strict=True))
            moved |= step > 0.01
            layout_moved = step > 0.01 and before == previous["target"] and bounds == target
            if (start == before and step > 0.01 and bounds == target
                    and i not in layout_steps and not allow_snap):
                issue("no intermediate pose between samples")
            if step > max_step and not allow_snap:
                issue(f"step {step:.2f} DIP exceeds {max_step:g}")
            if start is not None and not allow_overshoot:
                if any(x < min(a,b)-0.01 or x > max(a,b)+0.01
                       for x, a, b in zip(bounds, start, target, strict=True)):
                    issue("overshoot")
        previous = node
    if previous is not None:
        if not moved:
            issue("no sampled movement")
        # Reflow siblings can follow another node while always matching their target.
        if (previous["moving"] or (layout_moved and sample["tree"].get("animating", False))
                or any(abs(x-y) > 0.01 for x,y in zip(bounds,target,strict=True))):
            issue("unsettled at final sample")
    return issues


def export_scene(prefix, raw, output, args, ffmpeg):
    w, h = args.width, args.height
    trees = [json.loads(line.removeprefix("SALTY_FRAME ")) for line in output.splitlines()
             if line.startswith("SALTY_FRAME ")]
    samples = []
    with raw.open("rb") as stream:
        for index, (ms, tree) in enumerate(zip(args.times_ms, trees, strict=True)):
            if tree["time_ns"] != 1000000000 + ms*1000000:
                raise ValueError(f"Scene clock mismatch at {ms} ms")
            samples.append({"ms": ms, "image": f"{prefix.name}-{index}.png", "tree": tree,
                            "bgra_sha256": hashlib.sha256(stream.read(w*h*4)).hexdigest()})
    count = len(samples)
    strip = f"{prefix.name}-strip.png"
    subprocess.run([ffmpeg, "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo",
                    "-pixel_format", "bgra", "-s", f"{w}x{h}", "-i", raw, "-filter_complex",
                    f"split[stills][row];[row]tile={count}x1[strip]",
                    "-map", "[stills]", "-pix_fmt", "rgb24", "-start_number", "0", f"{prefix}-%d.png",
                    "-map", "[strip]", "-frames:v", "1", "-pix_fmt", "rgb24", "-update", "1", prefix.parent/strip],
                   check=True)
    issues = motion_issues(samples, args.watch, args.max_step, args.allow_snap,
                           args.allow_overshoot) if args.watch else []
    report = {
        "scene": args.scene, "source": str(args.app), "factory": args.factory,
        "host": platform.platform(), "renderer": "Direct2D software / WIC bitmap / DirectWrite",
        "font": "Inter Variable" if args.app.resolve() == (ROOT/"examples/sona.blood").resolve()
                else "Segoe UI with system fallback unless installed by the scene factory",
        "assets": str(args.assets) if args.assets else None, "scale": 1, "dpi": 96,
        "width": w, "height": h, "reduced_motion": args.reduced,
        "clicks_ms_xy": args.click, "keys_ms_vk": args.key, "strip": strip, "samples": samples,
        "watch": args.watch, "max_step_dip": args.max_step, "allow_snap": args.allow_snap,
        "allow_overshoot": args.allow_overshoot, "issues": issues,
    }
    dest = Path(f"{prefix}.json")
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8")
    print(prefix.parent/strip, dest)
    if issues:
        raise ValueError(f"Motion checks failed: {issues}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=940)
    parser.add_argument("--height", type=int, default=700)
    parser.add_argument("--movie", action="store_true")
    parser.add_argument("--atlas", action="store_true", help="Render the fixed 1200 by 800 photo scene")
    parser.add_argument("--app", type=Path, help="BLOOD application entry source or fixture")
    parser.add_argument("--assets", type=Path, help="copy this directory to assets/ in the scratch scene")
    parser.add_argument("--out", type=Path, help="directory for exported frames and reports")
    parser.add_argument("--key", nargs=2, type=int, action="append", default=[], metavar=("MS","VK"),
                        help="dispatch key down and up after any clicks at the same sample")
    parser.add_argument("--factory", default="scene()", help="BLOOD expression returning the initial application")
    parser.add_argument("--scene", default="scene", help="capture name for this run")
    parser.add_argument("--times-ms", nargs="+", type=int, default=[0], help="ordered sample times, starting with zero")
    parser.add_argument("--click", nargs=3, type=int, action="append", default=[], metavar=("MS","X","Y"),
                        help="dispatch a click before painting this sample, repeat to add more")
    parser.add_argument("--reduced", action="store_true", help="enable reduced motion for this scene")
    parser.add_argument("--watch", help="require one control by name or key to move and settle")
    parser.add_argument("--max-step", type=float, default=48, help="per-sample limit for each bounds component (DIPs)")
    parser.add_argument("--allow-snap", action="store_true", help="allow an instant state change")
    parser.add_argument("--allow-overshoot", action="store_true", help="allow motion beyond its destination")
    parser.add_argument("--blood", help="path to BLOOD 0.0.26")
    args = parser.parse_args()
    w, h = (1200,800) if args.atlas else (args.width,args.height)
    demo = "atlas" if args.atlas else "gallery"
    if os.name != "nt" or min(w,h) < (1 if args.app else 300) or max(w,h) > 2048 or args.movie and (w%2 or h%2):
        parser.error("Use Windows, dimensions up to 2048 (at least 300 for demos) and even movie dimensions")
    if args.app:
        if args.movie or args.atlas or not re.fullmatch("[A-Za-z0-9_-]+", args.scene):
            parser.error("--app uses named stills and strips. Use letters, numbers, _ or - in the scene name")
        if not 1 <= len(args.times_ms) <= 16 or args.times_ms[0] != 0 or args.times_ms != sorted(set(args.times_ms)):
            parser.error("Supply 1 to 16 increasing sample times beginning at zero")
        if not 0 < args.max_step < float("inf"):
            parser.error("Use a finite positive --max-step")
        try:
            scene_events(args.click, args.key, args.times_ms, w, h)
        except ValueError as exc:
            parser.error(str(exc))
        if args.assets and (not args.assets.is_dir() or (ROOT/"build").resolve().is_relative_to(args.assets.resolve())):
            parser.error("Supply an asset directory that does not contain the scratch build directory")
    elif args.assets or args.key or args.click or args.watch or args.reduced or args.times_ms != [0]:
        parser.error("Scene replay options require --app")
    compiler = shutil.which(args.blood or "blood")
    if compiler:
        compiler = str(Path(compiler).resolve())
    ffmpeg = shutil.which("ffmpeg")
    if not compiler or not ffmpeg:
        parser.error("BLOOD 0.0.26 and FFmpeg required")
    out = args.out or ROOT/"build/offscreen"
    (ROOT/"build").mkdir(exist_ok=True)
    out.mkdir(exist_ok=True, parents=True)
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB",None)
    with tempfile.TemporaryDirectory(dir=ROOT/"build",prefix="bitmap-") as tmp:
        path = Path(tmp)
        if args.app:
            entry = stage_scene(path, args)
            frames = len(args.times_ms)
        else:
            frames = stage(path,w,h,args.movie,demo)
            entry = f"salty.{demo}.main"
        exe = path/"bitmap.exe"
        subprocess.run([compiler,"build",entry,"--release","-o",exe.name],cwd=path,env=env,check=True)
        run = subprocess.run([exe], cwd=path, timeout=30, check=True, stdout=subprocess.PIPE if args.app else None)
        raw = path/"frames.bgra"
        if raw.stat().st_size != w*h*4*frames:
            raise ValueError("Incomplete frame stream")
        if args.app:
            export_scene(out/f"{args.scene}-{w}x{h}", raw, run.stdout.decode("utf8"), args, ffmpeg)
            return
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
