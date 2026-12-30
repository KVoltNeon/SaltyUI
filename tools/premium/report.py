"""Recalculate the Atlas tables from raw measurements, without running GUI apps."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from archived import snapshot

ROOT = Path(__file__).resolve().parents[2]


def checked(condition, why):
    if not condition:
        raise ValueError(why)


def p95(values):
    return sorted(values)[ceil(len(values)*.95)-1]


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def render(folder, pins):
    runs = read(folder/"atlas-windows.json")
    bursts = read(folder/"atlas-scroll.json")
    profile = read(folder/"atlas-profile.json")
    checked(runs["machine"] == bursts["machine"] == profile["machine"],"Host mismatch")
    checked(runs["source"] == bursts["source_pins"] == read(pins),"Source pins differ")
    for i, signature in enumerate(bursts["asset_sha256"]):
        path = ROOT/"assets/atlas"/f"{i}.jpg"
        checked(sha256(path.read_bytes()).hexdigest() == runs["assets"][path.name] == signature, path)
    names = {"adaptive":"SaltyUI adaptive", "rune":"Rune", "gpui":"GPUI",
             "salty":"SaltyUI default target", "software":"SaltyUI software"}
    lines = ["| Windows app | Launch ms | Click ms | Scroll ms | Private MiB | Working set MiB | Idle CPU |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for key,name in names.items():
        trials = [r for r in runs["trials"] if r["app"]==key]
        checked(len(trials)==5 and all(len(t["clicks_ms"])==len(t["scroll_ms"])==12 for t in trials),name)
        values = [[t["images_ms"] for t in trials], [v for t in trials for v in t["clicks_ms"]],
                  [v for t in trials for v in t["scroll_ms"]],[t["before"]["private_bytes"]/1048576 for t in trials],
                  [t["before"]["working_set_bytes"]/1048576 for t in trials],
                  [t["idle"]["cpu_pct_one_core"] for t in trials]]
        stats = runs["summary"][key]
        for field, data in zip(["launch_ms","click_ms","scroll_ms","private_mib","working_mib","idle_pct_one_core"],values):
            checked(stats[field]["median"]==round(median(data),3) and stats[field]["p95"]==round(p95(data),3),
                    f"{key} {field} mismatch")
        lines.append(f"| {name} | " + " | ".join(f"{median(data):.2f}" for data in values) + "% |")
    lines += ["", "| App | Save p95 ms | Wheel p95 ms | Scroll changes/s | Interval p95 ms | Intervals at least 50 ms |",
                   "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for key in ("adaptive","rune","gpui"):
        checked(runs["exe_sha256"][key] == bursts["binary_sha256"][key],"Binaries differ")
        trials = [b for b in bursts["trials"] if b["app"]==key]
        intervals = [ns for t in trials for ns in t["intervals_ns"]]
        checked(len(trials)==3 and len(intervals)==240 and all(sum(t["intervals_ns"])==t["elapsed_ns"] for t in trials),key)
        speed = median(len(t["intervals_ns"])*1e9/t["elapsed_ns"] for t in trials)
        click = runs["summary"][key]["click_ms"]["p95"]
        scroll = runs["summary"][key]["scroll_ms"]["p95"]
        lines.append(f"| {names[key]} | {click:.2f} | {scroll:.2f} | {speed:.2f} | {p95(intervals)/1e6:.2f} | {sum(t>=50000000 for t in intervals)} |")
    lines += ["","| DirectWrite layouts | Recording ms | Whole frame p50 ms | Whole frame p95 ms | BLOOD blocks |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for key in ("uncached","cached"):
        rows = [r for r in profile["trials"] if r["mode"]==key]
        checked(len(rows)==4 and all(r["frames"]==len(r["submit_ns"])==180 for r in rows),key)
        record = median(median(r["submit_ns"]) for r in rows)/1e6
        full = median(r["total_p50_ns"] for r in rows)/1e6
        slow = median(r["total_p95_ns"] for r in rows)/1e6
        lines.append(f"| {key.capitalize()} | {record:.3f} | {full:.3f} | {slow:.3f} | {sum(r['allocs'] for r in rows)} |")
    return "\n".join(lines)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, help="Check a new run against the current source pins")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.directory is not None:
        tables = render(args.directory, ROOT / "upstream.lock.json")
    else:
        # These results were recorded with the compiler pinned by v0.3.0.
        with snapshot("v0.3.0", "benchmarks/atlas-*.json", "upstream.lock.json") as tree:
            tables = render(tree / "benchmarks", tree / "upstream.lock.json")
    if args.check:
        guide = (ROOT/"docs/atlas.md").read_text(encoding="utf8")
        for section in tables.split("\n\n"):
            checked(section in guide,"Published table differs from evidence")
    print(tables)
