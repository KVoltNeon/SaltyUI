"""Generate or check the pinned external GPUI geometry oracle without opening a window."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = Path(__file__).with_suffix(".rs.in")
REFERENCE = ROOT.parent / "SaltyUI-references" / "gpui"
OUTPUT = ROOT / "benchmarks" / "gpui-geometry.json"
FIELDS = ("a", "b", "contains", "intersect", "intersects", "is_empty", "center", "right", "bottom", "union")


def git(directory, *args):
    return subprocess.check_output(["git", *args], cwd=directory, text=True).strip()


def compact(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def number(value):
    # Keep exact half-pixel centers and emit integer-valued results without ".0".
    return int(value) if isinstance(value, float) and value.is_integer() else value


def run(directory):
    revision = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8"))["gpui"]["rev"]
    if git(directory, "rev-parse", "HEAD") != revision or git(directory, "status", "--porcelain"):
        raise SystemExit(f"Use a clean GPUI reference checkout at {revision}.")
    example = directory / "crates/gpui/examples/salty_geometry_oracle.rs"
    source = FIXTURE.read_bytes()
    with example.open("xb") as out:
        out.write(source)
    try:
        stdout = subprocess.check_output([
            "cargo", "run", "--locked", "--release", "-j", "3", "-p", "gpui",
            "--example", "salty_geometry_oracle",
        ], cwd=directory)
    finally:
        if example.is_file() and example.read_bytes() == source:
            example.unlink()
    result = json.loads(stdout, parse_float=lambda token: number(float(token)))
    rects, cases = result["rects"], result["cases"]
    if len(rects) != 10 or len(cases) != 100:
        raise ValueError("Expected 10 inputs and 100 ordered pairs.")
    rows = []
    for i, row in enumerate(cases):
        if (row["a"], row["b"]) != divmod(i, len(rects)) or set(row) != set(FIELDS):
            raise ValueError(f"Incomplete geometry observation at pair {i}.")
        rows.append("    " + compact({key: row[key] for key in FIELDS}))
    return ('{\n  "revision": ' + compact(revision) + ',\n  "rects": ' + compact(rects) +
            ',\n  "cases": [\n' + ",\n".join(rows) + "\n  ]\n}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--check", action="store_true", help="Compare with the checked-in observations.")
    args = parser.parse_args()
    directory = args.reference.resolve(strict=True)
    if directory == ROOT or ROOT in directory.parents:
        parser.error("Use a GPUI checkout outside SaltyUI.")
    generated = run(directory)
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != generated:
            raise SystemExit("Pinned GPUI observations differ from the recorded fixture.")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(generated, encoding="utf-8", newline="\n")
    print("GPUI Bounds<Pixels>: 100 ordered pairs, 8 methods, 800 observations.")


if __name__ == "__main__":
    main()
