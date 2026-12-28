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


def release():
    """Audit archived hosted pixel pairs separately from local diagnostic traces."""
    for prefix in ("hosted", "hosted-final", "hosted-controls", "hosted-release"):
        if prefix == "hosted-release" and not (DATA/(prefix+"-1.json")).exists():
            continue
        first = read(prefix+"-1")
        for number in (1, 2):
            name = f"{prefix}-{number}"
            run = read(name)
            check(run["git"] == first["git"] and run["exe_sha256"] == first["exe_sha256"], name)
            check(set(run["exe_sha256"]) == {"baseline", "adaptive"}, name)
            check(len(run["trials"]) == 10 and not run.get("aborts"), name)
            check(all(t["upgraded"] == first["trials"][0]["upgraded"] for t in run["trials"]), name)
            inputs(name, run, None, first["machine"])
            for app in ("baseline", "adaptive"):
                samples = [v for t in run["trials"] if t["app"] == app for v in t["scroll_ms"]]
                print("  ", app, "wheel >=50ms", sum(v >= 50 for v in samples))
    trace = read("private-latency")
    private(trace, 5)
    private(read("private-turn"), 5)
    if (DATA/"private-extended.json").exists():
        private(read("private-extended"), 12)
    paint("animation-release", trace["machine"])
    paint("animation-turn", trace["machine"])


def private(trace, rounds):
    check(trace["dpi"] == 96 and trace["baseline"] == "0212979927d3555d57737a0125dfdc132e838ab9",
          "Local baseline")
    check(len(trace["pairs"]) == 2, "Local pairs")
    for i, pair in enumerate(trace["pairs"], 1):
        for app in ("baseline", "candidate"):
            rows = [r for r in pair["trials"] if r["app"] == app]
            for key, event in (("click", "up"), ("wheel", "wheel")):
                check(len(rows) == rounds and all(len(r[key]) == 12 for r in rows), key)
                times = []
                for sample in (s for r in rows for s in r[key]):
                    marks = [trace["marks"][kind] for kind, _ in sample]
                    pos = -1
                    for mark in (event, "paint", "begin", "end", "returned"):
                        pos = marks.index(mark, pos+1)
                    times.append(sample[pos][1]/1000)
                summary = pair["summary"][app][key]
                check(pct(times, .95) == summary["ms"]["total"]["p95"], key)
                check(sum(t >= 50 for t in times) == summary["stalls_50ms"], key)
                print("private", rounds, i, app, key, "p95", pct(times, .95))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--zip", type=Path, help="Match the historical first candidate ZIP member")
    mode.add_argument("--release", action="store_true", help="Check the release validation data")
    args = parser.parse_args()
    if args.release:
        return release()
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
