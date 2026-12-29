"""Compare Atlas wheel dispatch, scene assembly, presentation and desktop observation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from animation import insert, stats
from compare import ROOT, REF, digest, machine, trial
from premium import wheel_observer


def build(source, stage, compiler):
    for sub in ("src", "native"):
        shutil.copytree(source/sub, stage/sub)
    for path in ("package.blood", "examples/atlas.blood"):
        shutil.copy2(source/path, stage)
    app = stage/"src/app.blood"
    text = app.read_text(encoding="utf8")
    text = insert(text, "needs { Graphics, Desktop, Services, std.sys.Fs }",
                  "needs { Graphics, Desktop, Services, std.sys.Fs, std.sys.Stdio }")
    text = insert(text, "    let timers = Timers.new()", """
    let stamps = Vec.filled<u64>(4096,0)
    let count: u64 = 0
    let wheel_ns: u64 = 0
    let timers = Timers.new()""")
    text = insert(text, "            if e.kind == .Paint {", """
            if e.kind == .Wheel {
                if wheel_ns != 0 { return 8 }
                wheel_ns = std.perf.now_ns()
            }
            if e.kind == .Paint {""")
    draw = ("draw_native(app, mut windows.frames[i], e.data, e.time_ns)"
            if source == ROOT else "draw(app, mut windows.frames[i], e.data)")
    text = insert(text, "                "+draw,
                  "                let start_ns = std.perf.now_ns()\n                "+draw+
                  "\n                let scene_ns = std.perf.now_ns()")
    text = insert(text, "                if windows.frames[i].focused &&", """
                if wheel_ns != 0 {
                    let done_ns = std.perf.now_ns()
                    if count >= stamps.len() { return 9 }
                    stamps[count] = start_ns-wheel_ns
                    stamps[count+1] = scene_ns-start_ns
                    stamps[count+2] = done_ns-scene_ns
                    count += 3
                    wheel_ns = 0
                }
                if windows.frames[i].focused &&""")
    # Preserve either checkout and do no I/O on the critical path.
    end = text.rindex("    0\n}")
    app.write_text(text[:end]+"""
    for i in 0..count/3 {
        let j = 3*i
        let line = "${stamps[j]} ${stamps[j+1]} ${stamps[j+2]}\\n"
        let result = try std.sys.Stdio.write_out(line)
        if result.is_err() { return 7 }
    }
"""+text[end:], encoding="utf8")
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB", None)
    exe = stage/"atlas.exe"
    subprocess.run([compiler, "build", "salty.atlas.main", "-o", exe.name],
                   cwd=stage, env=env, check=True)
    return exe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", type=Path, default=REF/"blood-0.0.26/bin/blood.exe")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--pairs", type=int, default=10)
    parser.add_argument("--idle", type=float, default=2.0)
    args = wheel_observer.parse_options(parser, ROOT/"build/wheel.json")
    if not 0 < args.pairs <= 500 or args.rounds < 1 or args.idle <= 0:
        parser.error("Use positive settings and at most 500 pairs")
    sources = {"baseline": REF/"salty-020", "adaptive": ROOT}
    old = sources["baseline"]
    if (subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=old) !=
            subprocess.check_output(["git", "rev-parse", "v0.2.0^{commit}"], cwd=ROOT)
            or subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=old)):
        raise RuntimeError("Use a clean v0.2.0 checkout")
    trials = []
    output = dict(machine=machine(), dpi=96, columns_ms=[
        "wheel_to_paint", "assembly", "present", "internal_total", "desktop_observed"
    ], trials=trials, summary={})
    with tempfile.TemporaryDirectory(prefix="wheel-", dir=REF) as folder:
        base = Path(folder)
        apps = {k: build(v, base/k, args.blood.resolve()) for k, v in sources.items()}
        output["instrumented_sha256"] = {k: digest(path) for k, path in apps.items()}
        if args.diagnose_wheel:
            output["diagnostic"] = wheel_observer.metadata(time.perf_counter_ns())
        for i in range(args.rounds):
            launches = ((app, phase) for phase in wheel_observer.variants(args.diagnose_wheel, i)
                        for app in (reversed(apps) if i%2 else apps))
            for name, variant in launches:
                observer = wheel_observer.WheelObserver(variant, output["diagnostic"]["origin_ns"]) if variant else None
                path = base/"trace.txt"
                with path.open("wb") as stream:
                    result = trial(name, apps[name], args, False, stdout=stream, observer=observer)
                times = [[int(v)/1e6 for v in line.split()] for line in path.read_text().splitlines()]
                if (len(times) != 2*args.pairs or len(times) != len(result["scroll_ms"])
                        or any(len(t) != 3 for t in times)):
                    raise RuntimeError("Expected one complete paint per wheel")
                samples = [t+[round(sum(t), 6), dt] for t, dt in zip(times, result["scroll_ms"])]
                trials.append(dict(app=name, samples=samples))
                if observer:
                    trials[-1].update(round=i+1, variant=variant, observer=observer.samples)
                    print(i+1, variant, end=" ")
                print(name, stats([s[3] for s in samples]), stats([s[4] for s in samples]), flush=True)
    if args.diagnose_wheel:
        output["differences"] = wheel_observer.paired_differences(trials)
    for name in sources:
        by_variant = {}
        for variant in wheel_observer.variants(args.diagnose_wheel, 0):
            samples = [s for t in trials if t["app"] == name and t.get("variant") == variant for s in t["samples"]]
            by_variant[variant] = {key: stats([s[i] for s in samples])
                                   for i, key in enumerate(output["columns_ms"])}
        output["summary"][name] = by_variant if args.diagnose_wheel else by_variant[None]
    args.output.write_text(json.dumps(output, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
