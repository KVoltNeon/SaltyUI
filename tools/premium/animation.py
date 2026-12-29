"""Record native paint timestamps without screen capture, using a staged BLOOD build."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile
import time

from compare import ROOT, REF, digest, machine, user
from review import ACTIONS, demo, action


def insert(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Trace hook no longer matches " + old)
    return text.replace(old, new)


def instrument(stage):
    for directory in ("native", "src"):
        shutil.copytree(ROOT/directory, stage/directory)
    for source in ("package.blood", "examples/atlas.blood", "examples/gallery.blood"):
        shutil.copy2(ROOT/source, stage)
    path = stage/"src/app.blood"
    text = path.read_text(encoding="utf8")
    text = insert(text, "needs { Graphics, Desktop, Services, std.sys.Fs }",
                  "needs { Graphics, Desktop, Services, std.sys.Fs, std.sys.Stdio }")
    text = insert(text, "    let timers = Timers.new()", """
    let stamps = Vec.filled<u64>(8192*5,0)
    let count: u64 = 0
    let timers = Timers.new()""")
    draw = "                draw_native(app, mut windows.frames[i], e.data, e.time_ns)"
    text = insert(text, draw, "                let began = std.perf.now_ns()\n" + draw +
                  "\n                let assembled = std.perf.now_ns()")
    text = insert(text, "                if windows.frames[i].focused &&", """
                let returned = std.perf.now_ns()
                if count < stamps.len() {
                    stamps[count] = began
                    stamps[count+1] = assembled
                    stamps[count+2] = returned
                    stamps[count+3] = if windows.frames[i].animating() { 1 } else { 0 }
                    stamps[count+4] = if windows.frames[i].reduced_motion { 1 } else { 0 }
                    count += 5
                }
                if windows.frames[i].focused &&""")
    # Flush after the last window has closed. No I/O in the measured loop.
    tail = "    0\n}"
    i = text.rindex(tail)
    text = text[:i] + """
    for k in 0..count/5 {
        let j = k*5
        let line = "${stamps[j]} ${stamps[j+1]} ${stamps[j+2]} ${stamps[j+3]} ${stamps[j+4]}\\n"
        let result = try std.sys.Stdio.write_out(line)
        if result.is_err() { return 7 }
    }
""" + text[i:]
    path.write_text(text, encoding="utf8")


def stats(samples):
    if not samples:
        return {"n": 0}
    def pct(p):
        return round(sorted(samples)[math.ceil(len(samples)*p)-1], 3)
    return dict(n=len(samples), p50=round(statistics.median(samples), 3), p95=pct(.95),
                p99=pct(.99), max=round(max(samples), 3))


def trace(name, reduced, executable, refresh, stage):
    output = stage/"stamps.txt"
    with output.open("wb") as stream, demo(name, reduced=reduced, exe=executable, stdout=stream) as (_, hwnd):
        start = time.perf_counter()
        for at, *args in ACTIONS[name]:
            time.sleep(max(0, start+at-time.perf_counter()))
            action(hwnd, args)
        time.sleep(1.3)
        renderer = "default"
        if name == "atlas":
            renderer = "adaptive upgraded" if user.GetPropW(hwnd, "SaltyUI.Render.Upgraded") else "adaptive initial"
    frames = [list(map(int, line.split())) for line in output.read_text().splitlines()]
    if not frames or len(frames) >= 8192 or any(f[4] != int(reduced) for f in frames):
        raise RuntimeError("Incomplete trace or desktop preference prevents normal motion")
    if frames[-1][3]:
        raise RuntimeError("Window did not settle")
    # An interval begins only when the preceding paint requested another frame.
    # Do not include user think time or call the present return time a scanout.
    values = [(b[0]-a[0])/1e6 for a, b in zip(frames, frames[1:]) if a[3]]
    budget = 1000/refresh
    return dict(name=name, reduced=reduced, renderer=renderer, sha256=digest(executable),
                frame_ns="paint start, scene ready, present returned, animating, reduced",
                frames=frames, paint_interval_ms=stats(values), over_budget=sum(d > budget for d in values),
                missed_estimate=sum(max(0, int(d/budget+.5)-1) for d in values),
                stalls_50ms=sum(d >= 50 for d in values),
                assembly_ms=stats([(f[1]-f[0])/1e6 for f in frames[2:]]),
                present_ms=stats([(f[2]-f[1])/1e6 for f in frames[2:]]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", type=Path, default=REF/"blood-0.0.26/bin/blood.exe")
    parser.add_argument("--output", type=Path, default=ROOT/"build/animation.json")
    args = parser.parse_args()
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB", None)
    report = dict(machine=machine(), trials=[])
    with tempfile.TemporaryDirectory(prefix="motion-", dir=ROOT/"build") as folder:
        stage = Path(folder)
        instrument(stage)
        for name in ACTIONS:
            exe = stage/(name+".exe")
            subprocess.run([args.blood.resolve(), "build", f"salty.{name}.main", "-o", exe.name],
                           cwd=stage, env=env, check=True)
            for reduced in (False, True):
                sample = trace(name, reduced, exe, report["machine"]["refresh_hz"], stage)
                print(name, reduced, sample["paint_interval_ms"], sample["missed_estimate"],
                      sample["stalls_50ms"], flush=True)
                report["trials"].append(sample)
                args.output.write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
