"""Build and replay the Atlas wheel path without providing a window or graphics host."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from compiler_env import child_env
REF = ROOT.parent / "SaltyUI-references"
FIXTURE = Path(__file__).with_name("atlas_wheel.blood.in")
FIELDS = [f"{step}_p{q}_ns" for step in ("dispatch", "assembly", "total") for q in (50, 95, 99)]
FIELDS += ["total_max_ns", "allocations", "bytes", "edge_redraws", "edge_quiet",
           "commands_down", "commands_up", "nodes_down", "nodes_up"]
RESPONSE = """
        for hz in [60u32,120u32] {
            let view = browser(false,6)
            let frame = salty.Frame.new(0,0,box(0.0,0.0,packet.width,packet.height))
            frame.set_refresh_rate(hz)
            salty.draw_at(view,mut frame,packet,1000000)
            let input = salty.Event { kind: .Wheel, time_ns: 20000000,
                data: .{ x: 580.0, y: 560.0, delta: -1.0 } }
            if salty.dispatch(mut view,mut frame,input,mut out) != .Redraw { return 10 }
            salty.draw_at(view,mut frame,packet,24000000)
            let first = frame.animated_value(1,1005) ?? -1.0
            let wake = frame.animation_deadline() ?? 0
            if first < 0.0 || wake <= 24000000 { return 11 }
            salty.draw_at(view,mut frame,packet,wake)
            let second = frame.animated_value(1,1005) ?? -1.0
            salty.draw_at(view,mut frame,packet,250000000)
            if frame.animating() || (frame.animated_value(1,1005) ?? 0.0) != 96.0 { return 12 }
            let record = "$hz $first $wake $second\\n"
            let written = try std.sys.Stdio.write_out(record)
            if written.is_err() { return 13 }
        }
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources_digest(folder):
    contents = hashlib.sha256()
    for path in sorted(folder.glob("*.blood")):
        contents.update(path.name.encode()+b"\0"+path.read_bytes().replace(b"\r\n", b"\n"))
    return contents.hexdigest()


def stage(source, directory, compiler, legacy):
    for folder in ("src", "native"):
        shutil.copytree(source/folder, directory/folder)
    shutil.copy2(source/"package.blood", directory)
    atlas = source/"examples/atlas.blood"
    code, marker, _ = atlas.read_text(encoding="utf8").partition("pub fn main()")
    if not marker or "salty.run(" in code or "Desktop." in code:
        raise ValueError("Unexpected Atlas entry point")
    fixture = FIXTURE.read_text(encoding="utf8")
    if legacy:
        fixture = fixture.replace("// PAINT", "salty.draw(app,mut f,packet)")
    else:
        fixture = (fixture.replace("// SET_REDUCTION", "f.set_reduced_motion(true)")
                   .replace("// PAINT", "salty.draw_at(app,mut f,packet,now+4000000)")
                   .replace("// ASSERT_REST", "if f.animating() || f.animation_deadline().is_some() { return 14 }")
                   .replace("// INPUT_RESPONSE", RESPONSE))
    (directory/"atlas.blood").write_text(code+fixture, encoding="utf8", newline="\n")
    exe = directory/("wheel_model.exe" if os.name == "nt" else "wheel_model")
    env = child_env(cpu="x86-64")
    subprocess.run([compiler, "build", "salty.atlas.main", "--release", "-o", exe.name],
                   cwd=directory, env=env, check=True)
    return exe, dict(exe=digest(exe), atlas=digest(atlas), src=sources_digest(directory/"src"))


def sample(exe, legacy):
    raw = subprocess.check_output([exe], cwd=exe.parent, timeout=30, text=True)
    lines = raw.splitlines()
    values = dict(zip(FIELDS, map(int, lines[0].split()), strict=True))
    if values["edge_redraws"] + values["edge_quiet"] != 128 or len(lines) != (1 if legacy else 3):
        raise ValueError("Incomplete replay")
    response = []
    for line in lines[1:]:
        hz, first, wake, second = line.split()
        response.append(dict(hz=int(hz), first_dip=float(first), wake_after_wheel_ns=int(wake)-20000000,
                             second_dip=float(second)))
    return values, response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", default="blood")
    parser.add_argument("--previous", action="store_true", help="Include the archived pre-refinement snapshot")
    parser.add_argument("--rounds", type=int, default=6)
    parser.add_argument("--output", type=Path, default=ROOT/"build/wheel-model.json")
    args = parser.parse_args()
    compiler = shutil.which(args.blood)
    if not compiler or args.rounds < 1:
        parser.error("Select BLOOD 0.0.27 and a positive round count")
    version = subprocess.check_output([compiler, "--version"], text=True).strip()
    if not version.startswith("blood 0.0.27 "):
        parser.error(version)
    old = REF/"salty-020"
    tag = subprocess.check_output(["git","rev-parse","v0.2.0^{commit}"], cwd=ROOT, text=True).strip()
    if (subprocess.check_output(["git","rev-parse","HEAD"], cwd=old, text=True).strip() != tag or
            subprocess.check_output(["git","status","--porcelain","--","src","native",
                                     "package.blood","examples/atlas.blood"], cwd=old)):
        raise ValueError("Expected a clean v0.2.0 reference")
    sources = {"baseline": old, "working": ROOT}
    if args.previous:
        previous = REF/"salty-030-prewheel"
        if (sources_digest(previous/"src") != "0041109a687a09bcb6726e7093dca19494162e03d491ed27fe0c99bfb7080a51"
                or digest(previous/"examples/atlas.blood") != "3e4be565c87b3ee39a75376026ea186a4f78cf53927c3c0ca09bad8cfbbb31f1"):
            parser.error("The optional pre-refinement library and Atlas source snapshot must match the local candidate")
        sources["previous"] = previous
    report = dict(utc=datetime.now(timezone.utc).isoformat(), system=platform.platform(),
                  cpu=platform.processor(), compiler=version, baseline=tag, fixture=digest(FIXTURE),
                  driver=digest(Path(__file__)), mode="headless, no window, no native presentation",
                  warmup=128, measured=4096, boundary=128, hashes={}, trials=[], response={}, medians={})
    with tempfile.TemporaryDirectory(dir=REF, prefix="salty-headless-wheel-") as stage_dir:
        apps = {}
        for name, source in sources.items():
            apps[name], report["hashes"][name] = stage(source, Path(stage_dir)/name, compiler, name=="baseline")
        names = list(apps)
        for i in range(args.rounds):
            pivot = i % len(names)
            order = names[pivot:]+names[:pivot]
            if len(names)>2 and i//len(names)%2:
                order.reverse()
            for name in order:
                trial, poses = sample(apps[name], name=="baseline")
                if name == "working" and (trial["edge_redraws"] or any(p["first_dip"] <= 0 for p in poses)):
                    raise ValueError("Expected no boundary redraw and movement at the first 4 ms sample")
                if poses != report["response"].setdefault(name, poses):
                    raise ValueError("Inconsistent deterministic response")
                report["trials"].append(dict(app=name, round=i+1, **trial))
    for name in names:
        rows = [r for r in report["trials"] if r["app"] == name]
        summary = report["medians"][name] = {k:statistics.median(r[k] for r in rows) for k in FIELDS}
        print(name, summary["total_p50_ns"], summary["total_p95_ns"], "ns median p50/p95",
              summary["allocations"], "allocations", summary["edge_redraws"], "boundary redraws")
    print(report["response"])
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
