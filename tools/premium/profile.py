"""Paired native builds with and without the short-label cache."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile

from compare import ROOT, REF, digest, machine

# Count time on the paint thread from just before BeginDraw to just before
# EndDraw. Emit the trace after the last interval only. No production timers.
HOOK = """
#include <stdio.h>
static LARGE_INTEGER started, frequency;
static long long samples[180];
static size_t frameNumber;
static void record() {
    LARGE_INTEGER stamp;
    QueryPerformanceCounter(&stamp);
    if (frameNumber >= 20 && frameNumber < 200)
        samples[frameNumber - 20] = (stamp.QuadPart-started.QuadPart)*1000000000LL / frequency.QuadPart;
    if (++frameNumber == 200) {
        FILE *f = fopen("trace.txt","w");
        if (f) {
            for (auto ns : samples) fprintf(f,"%lld\\n",ns);
            fclose(f);
        }
    }
}
"""


def change(text, source, dest):
    if text.count(source) != 1:
        raise RuntimeError("Unexpected source for " + source)
    return text.replace(source, dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", type=Path, default=REF/"blood-0.0.26/bin/blood.exe")
    parser.add_argument("--output", type=Path, default=ROOT/"build/atlas-profile.json")
    parser.add_argument("--pairs", type=int, default=4)
    args = parser.parse_args()
    compiler = args.blood.resolve(strict=True)
    env = dict(os.environ)
    env.pop("BLOOD_DB", None)
    env.pop("SALTY_D2D", None)
    records = []
    report = dict(utc=datetime.now(timezone.utc).isoformat(), machine=machine(),
                  git=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                  renderer_sha256=digest(ROOT/"native/render_win.cpp"),
                  compiler=subprocess.check_output([compiler,"--version"],text=True).strip(),
                  warmup=20, measured=180, interval="Before BeginDraw to before EndDraw on the caller thread",
                  binary_sha256={}, trials=records)
    with tempfile.TemporaryDirectory(prefix="atlas-profile-") as d:
        stage = Path(d)
        for directory in ("native","src","assets"):
            shutil.copytree(ROOT/directory,stage/directory)
        for source in ("package.blood","examples/atlas.blood","benchmarks/atlas_profile.blood","benchmarks/atlas_runner.blood"):
            shutil.copy2(ROOT/source,stage)
        renderer = stage/"native/render_win.cpp"
        text = renderer.read_text(encoding="utf8")
        text = change(text, "#include <stdint.h>", "#include <stdint.h>\n" + HOOK)
        text = change(text, "    s->target->BeginDraw();",
                      "    QueryPerformanceFrequency(&frequency); QueryPerformanceCounter(&started); s->target->BeginDraw();")
        text = change(text, "    if (FAILED(s->target->EndDraw()))", "    record(); if (FAILED(s->target->EndDraw()))")
        variants = ["uncached","cached"]
        for key in variants:
            program = text if key=="cached" else change(text, "bool cache = bytes && n <= sizeof(Label::key);","bool cache = false;")
            renderer.write_text(program,encoding="utf8")
            exe = stage/(key+".exe")
            subprocess.run([compiler,"build","salty.atlas_profile.main","-o",exe.name],cwd=stage,env=env,check=True)
            report["binary_sha256"][key] = digest(exe)
        for i in range(args.pairs):
            for key in (variants[::-1] if i%2 else variants):
                trace = stage/"trace.txt"
                trace.unlink(missing_ok=True)
                run = json.loads(subprocess.check_output([stage/(key+".exe")],cwd=stage,env=env,timeout=25))
                times = [int(s) for s in trace.read_text().splitlines()]
                if len(times)!=180 or min(times)<=0:
                    raise RuntimeError("Incomplete renderer trace")
                print(key, statistics.median(times), run, flush=True)
                records.append(dict(mode=key, submit_ns=times, **run))
    for key in variants:
        print(key, "median of medians",statistics.median(statistics.median(r["submit_ns"]) for r in records if r["mode"]==key))
    args.output.write_text(json.dumps(report,indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
