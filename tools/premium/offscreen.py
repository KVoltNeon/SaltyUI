"""Replay a BLOOD application into a Windows or Linux bitmap without starting the desktop host."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from compiler_env import child_env
STARTER = (ROOT/"salty.lock").is_file()
RUNTIME = ROOT/"salty" if STARTER else ROOT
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

// A popup can reuse its trigger key. Keep the semantic tree separate
// from layout inspection so the blocked trigger never hides a live role.
@derive(std.Json)
priv struct SampleSemantic {
    priv key: str
    priv role: str
    priv label: str
    priv bounds: Vec<f32>
    priv native_bounds: Vec<f32>
    priv state: u32
}

pub fn sample_semantics(f: Frame) -> str {
    let nodes: Vec<ControlInfo> = []
    append_direct(mut nodes,f)
    let native = clipped_entries(f.access)
    let entries: Vec<SampleSemantic> = []
    for i in 0..nodes.len() {
        let n = nodes[i]
        let b = n.bounds
        let raw = native[i]
        entries.push(SampleSemantic { key:"${n.key}",role:n.role.clone(),label:n.label.clone(),
            bounds:[b.x,b.y,b.w,b.h],native_bounds:[raw.x,raw.y,raw.width,raw.height],state:raw.state })
    }
    std.json.encode(entries)
}

// Match the desktop candidate anchor. Emit only clipped DIP geometry.
pub fn sample_ime(f: Frame) -> str needs { Graphics } {
    if f.focused && !f.blurred && f.scene.ime_bounds() is .Some(caret) {
        let bar = caret.intersect(f.bounds)
        if !bar.is_empty() {
            let bounds: Vec<f32> = [bar.x,bar.y,bar.w,bar.h]
            return std.json.encode(bounds)
        }
    }
    "null"
}

// The scratch renderer can answer text hits and run timers without a window.
// Do not perform filesystem, clipboard, dialog or other desktop requests.
pub fn sample_effects<A: Application>(mut app: A, mut frame: Frame, mut out: Commands,
    mut timers: Timers, data: Packet, now: u64) -> bool needs { Graphics } {
    let i = 0u64
    while i < out.items.len() {
        if i >= 1024 { return false }
        match out.items[i] {
            .Hit { value, x, size, weight, start } => {
                let .Some(at) = text_hit(value,size,weight,x) else { return false }
                let hit = data
                hit.key = start+at
                if dispatch(mut app,mut frame,.{ kind: .Hit, data: hit, time_ns: now },mut out) == .Close { return false }
            }
            .After { token, ms } => timers.set(0,token,now+ms.to_u64()*1000000)
            _ => {}
        }
        i += 1
    }
    out.items.clear()
    true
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
        shutil.copytree(RUNTIME/d, tmp/d)
    with (tmp/"src/app.blood").open("a", encoding="utf8") as app:
        app.write(DRIVER)
        poll = "poll_hold(mut f,now)" if "fn poll_hold(" in (tmp/"src/actions.blood").read_text() else ".None"
        app.write(f"\npub fn sample_hold(mut f: Frame, now: u64) -> Option<Event> {{ {poll} }}\n")
    if sys.platform == "linux":
        shutil.copy2(RUNTIME/"package.blood", tmp/"package.blood")
        stage_cairo(tmp/"native/desktop_linux.c", w, h)
        return
    package = (RUNTIME/"package.blood").read_text()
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


def stage_cairo(render, w, h):
    """Reuse the GTK backing surface. Only the scratch build redirects presentation."""
    code = render.read_text(encoding="utf8")
    lookup = "static Window *lookup(uint64_t id) {"
    present = "if (ok) gtk_widget_queue_draw(w->area);"
    if code.count(lookup) != 1 or code.count(present) != 1:
        raise ValueError("Expected one GTK window lookup and one presentation site")
    code = code.replace(lookup, lookup + f"""
    static Window bitmap = {{.id = 1, .width = {w}, .height = {h}, .scale = 1}};
    if (id == 1) return &bitmap;""")
    code = code.replace(present, """
    if (!ok) return 0;
    cairo_surface_flush(w->surface);
    if (cairo_surface_status(w->surface) != CAIRO_STATUS_SUCCESS) return 0;
    FILE *out = fopen("frames.bgra", "ab");
    if (!out) return 0;
    const unsigned char *pixels = cairo_image_surface_get_data(w->surface);
    int stride = cairo_image_surface_get_stride(w->surface);
    for (int y = 0; y < w->height && ok; y++)
        ok = fwrite(pixels + y * stride, 4, w->width, out) == (size_t)w->width;
    if (fclose(out)) return 0;""")
    render.write_text("#include <stdio.h>\n" + code, encoding="utf8")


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


def key_parts(spec):
    *mods, vk = str(spec).lower().split("+")
    bits = {"shift": 1, "ctrl": 2, "alt": 4, "super": 16}
    if not re.fullmatch(r"[0-9]{1,3}", vk) or not 1 <= int(vk) <= 254:
        raise ValueError("Use a virtual key from 1 to 254")
    if len(mods) != len(set(mods)) or any(m not in bits for m in mods):
        raise ValueError("Prefix a key with shift+, ctrl+, alt+ or super+ once each")
    return int(vk), sum(bits[m] for m in mods)


def scene_events(clicks, keys, times, width, height, taps=(), pointers=(), inputs=()):
    events = []
    effects = "if !salty.sample_effects(mut app,mut frame,mut out,mut timers,event.data,now) { return 4 }"
    for action, ms, x, y, delta in [("click", *click, 0) for click in clicks] + list(pointers):
        if ms not in times[1:] or not (0 <= x < width and 0 <= y < height):
            raise ValueError("Pointer input needs a sample after the initial paint and a point in the viewport")
        if type(delta) not in (float, int) or not -3.4028234e38 <= delta <= 3.4028234e38:
            raise ValueError("Wheel delta must be a finite f32")
        button = 2 if action.startswith("secondary-") else 1
        precise = int(action == "precise-wheel")
        kinds = {"click": "salty.Kind.Down, salty.Kind.Up", "move": "salty.Kind.Move",
                 "down": "salty.Kind.Down", "up": "salty.Kind.Up", "wheel": "salty.Kind.Wheel"}[
                     "wheel" if precise else action.removeprefix("secondary-")]
        check = f"if frame.hit({x}.0,{y}.0) == 0 {{ return 3 }}" if action == "click" else ""
        events.append(f"""
            if ms == {ms} {{
                {check}
                for kind in [{kinds}] {{
                    let code: u32 = if kind == .Down {{ 3 }} else if kind == .Up {{ 4 }} else if kind == .Move {{ 5 }} else {{ 6 }}
                    let mouse = salty.Packet {{ key: if code < 5 {{ {button} }} else {{ {precise} }}, kind: code,
                        x: {x}.0, y: {y}.0, delta: {float(delta)} }}
                    let event = salty.Event {{ kind, data: mouse, time_ns: now }}
                    if salty.dispatch(mut app,mut frame,event,mut out) == .Close {{ return 4 }}
                    {effects}
                }}
            }}""")

    for ms, name in taps:
        if ms not in times[1:] or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise ValueError("Taps need a sample after the initial paint and a name using letters, numbers, _, . or -")
        events.append(f"""
            if ms == {ms} {{
                frame.time_ns = now
                let outcome = salty.interact(mut app,mut frame,mut out,frame.snapshot(),"{name}",.Click)
                if outcome is .Delivered(.Close) {{ return 4 }}
                if !(outcome is .Delivered(_)) {{
                    let _ = try std.sys.Stdio.write_err_bytes("Tap {name} at {ms} ms needs a unique enabled and unobscured target\\n")
                    return 3
                }}
                if !salty.sample_effects(mut app,mut frame,mut out,mut timers,.{{ kind: 3 }},now) {{ return 4 }}
            }}""")
    for ms, spec in keys:
        phase, _, suffix = str(spec).lower().partition("+")
        kinds = {"down": "salty.Kind.KeyDown", "up": "salty.Kind.KeyUp", "repeat": "salty.Kind.KeyDown"}
        key, modifiers = key_parts(suffix if phase in kinds else spec)
        transitions = kinds.get(phase, "salty.Kind.KeyDown, salty.Kind.KeyUp")
        repeat = ", delta: 1.0" if phase == "repeat" else ""
        if ms not in times[1:]:
            raise ValueError("Keys need a sample after the initial paint")
        events.append(f"""
            if ms == {ms} {{
                for kind in [{transitions}] {{
                    let event = salty.Event {{ kind, data: .{{ key: {key}, modifiers: {modifiers}{repeat} }}, time_ns: now }}
                    if salty.dispatch(mut app,mut frame,event,mut out) == .Close {{ return 4 }}
                    {effects}
                }}
            }}""")
    for kind, ms, value, *cursor in inputs:
        if ms not in times[1:] or kind not in ("Text", "Composition") or "\0" in value:
            raise ValueError("Text needs a sample after the initial paint and no NUL")
        packet = ""
        if cursor:
            data = value.encode("utf8")
            at = cursor[0]
            if (kind != "Composition" or len(cursor) != 1 or type(at) is not int or
                    not 0 <= at <= len(data) or at < len(data) and data[at] & 192 == 128):
                raise ValueError("The preedit cursor needs a UTF-8 byte boundary")
            packet = f" key: {at+1} "
        # Quote every scalar, including BLOOD interpolation and string delimiters.
        literal = "".join(f"\\u{{{ord(c):x}}}" for c in value)
        events.append(f"""
            if ms == {ms} {{
                let event = salty.Event {{ kind: .{kind}, data: .{{{packet}}}, text: "{literal}", time_ns: now }}
                if salty.dispatch(mut app,mut frame,event,mut out) == .Close {{ return 4 }}
                {effects}
            }}""")
    return "".join(events)


def preview_manifest(source):
    """Only an explicit entry package cap list needs Stdio for the JSON driver."""
    depth = 0
    # Ignore strings and comments when counting package and dependency braces.
    for token in re.finditer(r'//[^\n]*|"(?:\\.|[^"\\])*"|[{}]|\bcaps\s*:\s*\[', source):
        if token[0] == "{":
            depth += 1
        elif token[0] == "}":
            depth -= 1
        elif depth == 1 and token[0].startswith("caps"):
            pos = token.end()
            caps = re.sub(r"//[^\n]*", "", source[pos:]).partition("]")[0]
            if not re.search(r"\.Stdio\b", caps):
                return source[:pos] + (".Stdio, " if caps.strip() else ".Stdio") + source[pos:]
            break
    return source


def stage_workspace(tmp, root, app, package):
    """Stage flat source packages, including native bindings, without copying app data."""
    workspace = root/"workspace.blood"
    source = re.sub(r"//[^\n]*", "", workspace.read_text(encoding="utf-8-sig"))
    field = re.search(r"\bmembers\s*:\s*\[([^\]]*)\]", source)
    members = re.findall(r'"([^"]+)"', field[1]) if field else []
    if package not in members or app.resolve().parent != (root/package).resolve():
        raise ValueError("--app must belong to a declared package directly under --workspace")
    shutil.copy2(workspace, tmp)
    if (root/"package.lock").is_file():
        shutil.copy2(root/"package.lock", tmp)
    for name in members:
        if name == "salty":
            continue
        if not re.fullmatch(r"[\w-][\w.-]*", name):
            raise ValueError(f"Expected a flat workspace member, got {name!r}")
        dest = tmp/name
        dest.mkdir()
        for path in (root/name).iterdir():
            if name == package and path.name in (app.name, "package.blood"):
                continue  # Both generated files must be writable even with read-only sources.
            if path.suffix.lower() in {".blood", ".c", ".cpp", ".m", ".inc", ".h"} and path.is_file():
                shutil.copy2(path, dest)
    source = (root/package/"package.blood").read_text(encoding="utf-8-sig")
    (tmp/package/"package.blood").write_text(preview_manifest(source), encoding="utf8")
    return tmp/package


def stage_scene(tmp, args):
    events = scene_events(args.click, args.key, args.times_ms, args.width, args.height, args.tap,
                          args.pointers, args.inputs)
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
        if args.workspace:
            client = stage_workspace(tmp, args.workspace, args.app, package)
        else:
            client = tmp/package
            client.mkdir()
            templates = ROOT/"tests/consumer"
            workspace = (templates/"workspace.blood.in").read_text(encoding="utf8")
            manifest = (templates/"package.blood.in").read_text(encoding="utf8")
            manifest = manifest.replace('"desk"', f'"{package}"').replace('"desk.main"', f'"{entry}.main"')
            (tmp/"workspace.blood").write_text(workspace.replace('"desk"', f'"{package}"'), encoding="utf8")
            (client/"package.blood").write_text(preview_manifest(manifest), encoding="utf8")
            for path in args.app.parent.glob("*.blood"):
                if path != args.app and path.name != "package.blood":
                    shutil.copy2(path, client/path.name)

    if args.assets:
        shutil.copytree(args.assets, tmp/"assets", dirs_exist_ok=True)
    driver = (HERE/"scene.blood.in").read_text(encoding="utf8")
    if args.font:
        shutil.copyfile(args.font, tmp/"preview.ttf")
        driver = driver.replace("let app = @FACTORY@", """
        if !salty.install_font("preview.ttf") { return 5 }
        let app = @FACTORY@""")
    elif args.app.resolve() == (ROOT/'examples/sona.blood').resolve():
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


def shortening_reason(node):
    height = node["bounds"][3]
    needed = node.get("font", {}).get("line_height", 0)
    if needed > height:
        return f"needs {needed:g} DIP of line height, has {height:g}"
    if node["intrinsic"] > node["available"]:
        return f"needs {node['intrinsic']:g} DIP across, has {node['available']:g}"
    return f"check height ({height:g} DIP)"


def scene_records(output, times):
    trees = [json.loads(line.removeprefix("SALTY_FRAME ")) for line in output.splitlines()
             if line.startswith("SALTY_FRAME ")]
    semantics = [json.loads(line.removeprefix("SALTY_ACCESS ")) for line in output.splitlines()
                 if line.startswith("SALTY_ACCESS ")]
    anchors = [json.loads(line.removeprefix("SALTY_IME ")) for line in output.splitlines()
               if line.startswith("SALTY_IME ")]
    for ms, tree, entries, anchor in zip(times, trees, semantics, anchors or [None]*len(trees), strict=True):
        if tree["time_ns"] != 1000000000 + ms*1000000:
            raise ValueError(f"Scene clock mismatch at {ms} ms")
        if anchor is not None and (not isinstance(anchor, list) or len(anchor) != 4 or
                any(type(n) not in (int, float) or not math.isfinite(n) for n in anchor) or
                anchor[2] <= 0 or anchor[3] <= 0):
            raise ValueError(f"Invalid IME geometry at {ms} ms")
        yield {"ms": ms, "tree": tree, "semantics": entries, "ime_bounds": anchor}


def export_scene(prefix, raw, output, args, ffmpeg):
    w, h = args.width, args.height
    if raw.stat().st_size != w*h*4*len(args.times_ms):
        raise ValueError("Expected exactly one complete BGRA frame per sample")
    samples = []
    with raw.open("rb") as stream:
        for index, record in enumerate(scene_records(output, args.times_ms)):
            samples.append({**record, "image": f"{prefix.name}-{index}.png",
                            "bgra_sha256": hashlib.sha256(stream.read(w*h*4)).hexdigest()})
    count = len(samples)
    columns = count if count <= 16 else 8
    rows = (count+columns-1)//columns
    strip = f"{prefix.name}-strip.png"
    subprocess.run([ffmpeg, "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo",
                    "-pixel_format", "bgra", "-s", f"{w}x{h}", "-i", raw, "-filter_complex",
                    f"split[stills][row];[row]tile={columns}x{rows}:nb_frames={count}[strip]",
                    "-map", "[stills]", "-pix_fmt", "rgb24", "-start_number", "0", f"{prefix}-%d.png",
                    "-map", "[strip]", "-frames:v", "1", "-pix_fmt", "rgb24", "-update", "1", prefix.parent/strip],
                   check=True)
    issues = motion_issues(samples, args.watch, args.max_step, args.allow_snap,
                           args.allow_overshoot) if args.watch else []
    report = {
        "scene": args.scene, "source": str(args.app), "factory": args.factory,
        "host": platform.platform(),
        "renderer": "Cairo / Pango" if sys.platform == "linux" else "Direct2D software / WIC bitmap / DirectWrite",
        "font": args.font.name if args.font else "Inter Variable" if args.app.resolve() == (ROOT/"examples/sona.blood").resolve()
                else "Pango system families unless installed by the scene factory" if sys.platform == "linux" else "Segoe UI with system fallback unless installed by the scene factory",
        "assets": str(args.assets) if args.assets else None, "scale": 1, "dpi": 96,
        "width": w, "height": h, "reduced_motion": args.reduced,
        "clicks_ms_xy": args.click, "taps_ms_name": args.tap, "keys_ms_vk": args.key, "strip": strip, "samples": samples,
        "pointer_events": args.pointers, "text_events": [(kind, ms) for kind, ms, *_ in args.inputs],
        "watch": args.watch, "max_step_dip": args.max_step, "allow_snap": args.allow_snap,
        "allow_overshoot": args.allow_overshoot, "issues": issues,
    }
    dest = Path(f"{prefix}.json")
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8")
    print(prefix.parent/strip, dest)
    seen = set()
    for sample in samples:
        for node in sample["tree"]["nodes"]:
            if node["visible"] and node["shortened"] and node["key"] not in seen:
                seen.add(node["key"])
                print(f"Shortened at {sample['ms']} ms: {node['name']} [{node['key']}] {shortening_reason(node)}")
    if issues:
        raise ValueError(f"Motion checks failed: {issues}")


def viewport(value):
    if not re.fullmatch(r"[0-9]{1,4}x[0-9]{1,4}", value):
        raise argparse.ArgumentTypeError(f"Expected WIDTHxHEIGHT, got {value!r}")
    return tuple(map(int, value.split("x")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, help="viewport width (default 940)")
    parser.add_argument("--height", type=int, help="viewport height (default 700)")
    parser.add_argument("--sizes", nargs="+", type=viewport, metavar="WxH",
                        help="replay the same scene from fresh state at each size, e.g. 360x800 1120x800")
    parser.add_argument("--movie", action="store_true")
    parser.add_argument("--atlas", action="store_true", help="Render the fixed 1200 by 800 photo scene")
    parser.add_argument("--workspace", type=Path, help="prepared flat BLOOD workspace containing the entry package")
    parser.add_argument("--app", type=Path, help="BLOOD application entry source or fixture")
    parser.add_argument("--font", type=Path, help="load a private font before constructing the scene")
    parser.add_argument("--assets", type=Path, help="copy this directory to assets/ in the scratch scene")
    parser.add_argument("--out", type=Path, help="directory for exported frames and reports")
    parser.add_argument("--key", nargs=2, action="append", default=[], metavar=("MS","VK"),
                        help="send a key chord like ctrl+35, or prefix with down+, repeat+ or up+ for one transition")
    pointer_actions = ("move", "down", "up", "secondary-down", "secondary-up")
    for action in pointer_actions:
        parser.add_argument("--"+action, dest=action, nargs=3, type=int, action="append", default=[], metavar=("MS","X","Y"))
    for action in ("wheel", "precise-wheel"):
        parser.add_argument("--"+action, nargs=4, action="append", default=[], metavar=("MS","X","Y","DELTA"),
                            help="send normalized wheel steps" if action == "wheel" else "mark even full wheel steps as precise")
    for action in ("composition", "text"):
        parser.add_argument("--"+action, nargs=2, action="append", default=[], metavar=("MS","VALUE"),
                            help="send preedit or committed text after key events")
    parser.add_argument("--composition-at", nargs=3, action="append", default=[], metavar=("MS","BYTE","VALUE"),
                        help="send preedit with a zero-based UTF-8 cursor offset before committed text")
    parser.add_argument("--factory", default="scene()", help="BLOOD expression returning the initial application")
    parser.add_argument("--scene", default="scene", help="capture name for this run")
    parser.add_argument("--times-ms", nargs="+", type=int, default=[0], help="ordered sample times, starting with zero")
    parser.add_argument("--click", nargs=3, type=int, action="append", default=[], metavar=("MS","X","Y"),
                        help="dispatch a click before painting this sample, repeat to add more")
    parser.add_argument("--tap", nargs=2, action="append", default=[], metavar=("MS","NAME"),
                        help="click a unique control's visible center after coordinate clicks and before keys")
    parser.add_argument("--reduced", action="store_true", help="enable reduced motion for this scene")
    parser.add_argument("--watch", help="require one control by name or key to move and settle")
    parser.add_argument("--max-step", type=float, default=48, help="per-sample limit for each bounds component (DIPs)")
    parser.add_argument("--allow-snap", action="store_true", help="allow an instant state change")
    parser.add_argument("--allow-overshoot", action="store_true", help="allow motion beyond its destination")
    parser.add_argument("--blood", help="path to BLOOD 0.0.27")
    args = parser.parse_args()
    if STARTER:
        if not (RUNTIME/"src/app.blood").is_file():
            parser.error("Restore the framework with blood run salty.blood -- offline")
        args.workspace = args.workspace or ROOT
        if not args.app:
            args.app = ROOT/"desk/main.blood"
            args.assets = args.assets or ROOT/"assets"
            if not args.font and (args.assets/"InterVariable.ttf").is_file():
                args.font = args.assets/"InterVariable.ttf"
            if args.factory == "scene()":
                args.factory = "library()"
    if os.name != "nt" and not (sys.platform == "linux" and sys.byteorder == "little"):
        parser.error("Offscreen capture requires Windows or little-endian Linux")
    if args.sizes and (args.width is not None or args.height is not None):
        parser.error("Choose --sizes or --width and --height")
    width = 940 if args.width is None else args.width
    height = 700 if args.height is None else args.height
    sizes = args.sizes or [(1200,800) if args.atlas else (width,height)]
    if len(set(sizes)) != len(sizes):
        parser.error("Use distinct sizes so each report has its own filename")
    for w, h in sizes:
        if min(w,h) < (1 if args.app else 300) or max(w,h) > 2048 or args.movie and (w%2 or h%2):
            parser.error(f"{w}x{h}: use dimensions up to 2048 (at least 300 for demos) and even movie dimensions")
    if args.app:
        if args.movie or args.atlas or not re.fullmatch("[A-Za-z0-9_-]+", args.scene):
            parser.error("--app uses named stills and strips. Use letters, numbers, _ or - in the scene name")
        if not 1 <= len(args.times_ms) <= 64 or args.times_ms[0] != 0 or args.times_ms != sorted(set(args.times_ms)):
            parser.error("Supply 1 to 64 increasing sample times beginning at zero")
        if not 0 < args.max_step < float("inf"):
            parser.error("Use a finite positive --max-step")
        try:
            args.tap = [(int(ms), name) for ms, name in args.tap]
            args.key = [(int(ms), int(spec) if spec.isdecimal() else spec) for ms, spec in args.key]
            args.pointers = [(action, *point, 0) for action in pointer_actions for point in getattr(args, action)]
            for action, steps in (("wheel", args.wheel), ("precise-wheel", args.precise_wheel)):
                args.pointers += [(action, int(ms), int(x), int(y), float(delta)) for ms, x, y, delta in steps]
            args.inputs = [("Composition", int(ms), value) for ms, value in args.composition]
            args.inputs += [("Composition", int(ms), value, int(at)) for ms, at, value in args.composition_at]
            args.inputs += [("Text", int(ms), value) for ms, value in args.text]
        except ValueError as exc:
            parser.error(str(exc))
        if args.font and not args.font.is_file():
            parser.error("Supply a font file with --font")
        if args.assets and (not args.assets.is_dir() or (ROOT/"build").resolve().is_relative_to(args.assets.resolve())):
            parser.error("Supply an asset directory that does not contain the scratch build directory")
    elif (args.sizes or args.workspace or args.font or args.assets or args.key or args.click or args.tap
          or any(getattr(args, action) for action in pointer_actions) or args.wheel or args.precise_wheel or args.text or args.composition
          or args.composition_at or args.watch or args.reduced or args.times_ms != [0]):
        parser.error("Scene replay options require --app")
    compiler = shutil.which(args.blood or "blood")
    if compiler:
        compiler = str(Path(compiler).resolve())
    ffmpeg = shutil.which("ffmpeg")
    if not compiler or not ffmpeg:
        parser.error("BLOOD 0.0.27 and FFmpeg required")
    out = args.out or ROOT/"build/offscreen"
    (ROOT/"build").mkdir(exist_ok=True)
    out.mkdir(exist_ok=True, parents=True)
    failed = False
    for w, h in sizes:
        try:
            if len(sizes) > 1:
                print(f"{args.scene} {w}x{h}", flush=True)
            args.width, args.height = w, h
            capture(args, compiler, ffmpeg, out)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"{args.scene} {w}x{h} failed: {exc}", file=sys.stderr)
            failed = True
    if failed:
        raise SystemExit(1)


def capture(args, compiler, ffmpeg, out):
    w, h = args.width, args.height
    demo = "atlas" if args.atlas else "gallery"
    env = child_env(cpu="x86-64")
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
