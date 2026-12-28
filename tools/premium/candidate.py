"""Validate the 0.3 Windows measurement set and print a compact review."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/"benchmarks/030"


def read(name):
    return json.loads((DATA/(name+".json")).read_text(encoding="utf8"))


def check(ok, context):
    if not ok:
        raise ValueError(context)


def pct(values, q):
    return round(sorted(values)[ceil(q*len(values))-1], 3)


def inputs(name, run, burst, machine):
    pins = json.loads((ROOT/"upstream.lock.json").read_text(encoding="utf8"))
    check(run["machine"] == machine and run["dpi"] == 96, name)
    check(run["source"] == pins, "Reference pins changed")
    for i in range(7):
        path = ROOT/f"assets/atlas/{i}.jpg"
        check(sha256(path.read_bytes()).hexdigest() == run["assets"][path.name], path)
    if burst:
        check(burst["machine"] == machine and burst["dpi"] == 96, name)
        check(run["exe_sha256"] == burst["binary_sha256"], "Mixed binaries")
        check(pins == burst["source_pins"], "Mixed pins")
        check([run["assets"][f"{i}.jpg"] for i in range(7)] == burst["asset_sha256"], "Mixed photos")
    for app in run["exe_sha256"]:
        rows = [r for r in run["trials"] if r["app"] == app]
        check(len(rows) == 5, name)
        values = []
        for field, key in (("clicks_ms", "click_ms"), ("scroll_ms", "scroll_ms")):
            check(all(len(r[field]) == 12 for r in rows), name)
            sample = [t for r in rows for t in r[field]]
            check(min(sample) > 0, key)
            p95 = pct(sample,.95)
            check(p95 == run["summary"][app][key]["p95"], (name,app,key))
            values.append(p95)
        stats = ""
        if burst:
            trials = [r for r in burst["trials"] if r["app"] == app]
            delays = [t/1e6 for r in trials for t in r["intervals_ns"]]
            check(len(trials) == 3 and len(delays) == 240 and min(delays) > 0, name)
            summary = burst["summary"][app]
            long = sum(d >= 50 for d in delays)
            rate = median(t["scrolls_per_second"] for t in trials)
            check(long == summary["at_least_50_ms"] and rate == summary["median_trial_scrolls_per_second"], app)
            check(pct(delays,.95) == summary["interval_ms"]["p95"], app)
            stats = f"  {rate} changes/s, {long} intervals >=50ms"
        print(f"{name} {app} click/wheel p95 {values[0]}/{values[1]} ms"+stats)


def paint(name, machine):
    report = read(name)
    check(report["machine"] == machine, name)
    seen = set()
    for row in report["trials"]:
        key = (row["name"], row["reduced"])
        check(key not in seen, key)
        seen.add(key)
        frames = row["frames"]
        check(len(frames)>2 and frames[-1][3] == 0, "Unsettled")
        check(all(a<=b<=c and r==key[1] for a,b,c,_,r in frames), key)
        gaps = [(b[0]-a[0])/1e6 for a,b in zip(frames,frames[1:]) if a[3]]
        summary = row["paint_interval_ms"]
        check(len(gaps) == summary["n"] and bool(gaps) != key[1], key)
        if gaps:
            check(pct(gaps,.95)==summary["p95"] and pct(gaps,.99)==summary["p99"], key)
            check(sum(d>=50 for d in gaps)==row["stalls_50ms"], key)
        print(name, key, summary)
    check(seen == {(app,red) for app in ("atlas","gallery") for red in (True,False)}, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, help="Also match the exact Windows ZIP member")
    args = parser.parse_args()
    machine = read("paired")["machine"]
    for run, burst in [("paired","continuous"), ("paired2","continuous2"), ("paired3",None),
                       ("paired-rc","continuous-rc"), ("paired-package",None)]:
        inputs(run, read(run), read(burst) if burst else None, machine)
    for name in ("animation-rc","animation-package"):
        paint(name, machine)
    if args.zip:
        with ZipFile(args.zip) as z:
            check(sha256(z.read("atlas.exe")).hexdigest() == read("paired-package")["exe_sha256"]["adaptive"],
                  "The Windows ZIP contains a different Atlas executable")
        print("Measured Atlas binary matches the ZIP.")


if __name__ == "__main__":
    main()
