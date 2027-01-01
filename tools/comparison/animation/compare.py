"""Headless interaction traces against the pinned Rune and GPUI implementations."""
import argparse
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from compiler_env import child_env
REFS = ROOT.parent / "SaltyUI-references"
PINS = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8"))
SUFFIX = ".exe" if os.name == "nt" else ""


def run(path, *args):
    env = child_env()
    return subprocess.check_output(list(map(str, args)), cwd=path, env=env, encoding="utf-8").strip()


def checkout(name):
    path = (REFS / name).resolve()
    if (path.is_relative_to(ROOT) or run(path, "git", "rev-parse", "HEAD") != PINS[name]["rev"]
            or run(path, "git", "status", "--porcelain")):
        raise SystemExit(f"Use a clean external {name} checkout at {PINS[name]['rev']}")
    return path


def run_gpui():
    ref = checkout("gpui")
    case = ref / "crates/gpui/tests/salty_lifecycle.rs"
    source = (HERE / "gpui.rs.in").read_bytes()
    with case.open("xb") as out:
        out.write(source)
    try:
        shutil.copystat(HERE / "gpui.rs.in", case)
        return run(ref, "cargo", "test", "--locked", "--release", "--target-dir", ref / "target",
                   "-j", "2", "-p", "gpui", "--features", "test-support", "--test", "salty_lifecycle",
                   "--", "--nocapture")
    finally:
        if case.is_file() and case.read_bytes() == source:
            case.unlink()


def run_rune(tmp):
    ref = checkout("rune")
    opts = ["--edition=2024", "-O", "-L", str(tmp)]
    if os.name == "nt":
        opts += ["-C", "linker=rust-lld"]
    for name in ("rune-alloc", "rune-motion"):
        crate = name.replace("-", "_")
        target = tmp / f"lib{crate}.rlib"
        run(ref, "rustc", *opts, "--crate-type=rlib", "--crate-name", crate, f"crates/{name}/src/lib.rs", "-o", target)
        opts += ["--extern", f"{crate}={target}"]
    binary = tmp / ("rune" + SUFFIX)
    run(ref, "rustc", *opts, "--crate-name", "salty_lifecycle", HERE / "rune.rs.in", "-o", binary)
    return run(tmp, binary)


def run_blood(tmp, blood):
    project = tmp / "actual"
    project.mkdir()
    for folder in ("src", "native"):
        shutil.copytree(ROOT / folder, project / folder)
    for config in ("package.blood", "workspace.blood"):
        shutil.copyfile(ROOT / config, project / config)
    shutil.copyfile(HERE / "trace.blood.in", project / "trace.blood")
    binary = tmp / ("salty" + SUFFIX)
    run(project, blood, "build", "salty.main", "--release", "-o", binary)
    return run(project, binary)


def parse(output, prefix):
    rows = {}
    for line in output.splitlines():
        if line.startswith(prefix + " "):
            _, name, value, extra = line.split()
            if name in rows:
                raise ValueError(f"Duplicate {name}")
            rows[name] = (float(value), float(extra))
    return rows


def compare(group, reference, actual):
    if len(reference) != 10 or list(reference) != list(actual):
        raise SystemExit(f"Trace names differ for {group}: {list(reference)} versus {list(actual)}")
    rows = []
    for name, (x, extra) in reference.items():
        observed, observed_extra = actual[name]
        velocity = group == "rune" and name in ("before", "retarget", "after")
        metric = "velocity" if velocity else "mounted" if group == "rune" else "callbacks"
        valid = math.isclose(x, observed, abs_tol=1e-4)
        valid &= math.isclose(extra, observed_extra, abs_tol=0.001 if velocity else 0)
        rows.append(dict(case=name, reference=x, salty=observed, metric=metric,
                         reference_extra=extra, salty_extra=observed_extra, matched=valid))
    return rows


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--blood", default=os.environ.get("BLOOD", "blood"))
    args.add_argument("--write", action="store_true", help="Record a local run as checked-in evidence")
    config = args.parse_args()
    blood = shutil.which(config.blood)
    if not blood or not run(ROOT, blood, "--version").startswith("blood 0.0.30 "):
        raise SystemExit("Use BLOOD 0.0.30")
    report = dict(platform=platform.platform(), arch=platform.machine(), blood=run(ROOT, blood, "--version"))
    with TemporaryDirectory(dir=REFS, prefix="salty-animation-") as directory:
        tmp = Path(directory)
        actual = run_blood(tmp, blood)
        for name, result in (("rune", run_rune(tmp)), ("gpui", run_gpui())):
            rows = compare(name, parse(result, "OBS"), parse(actual, name))
            report[name] = dict(revision=PINS[name]["rev"], rustc=run(checkout(name), "rustc", "--version"), data=rows)
            print(name, sum(row["matched"] for row in rows), "of", len(rows), "sample pairs")
            for row in rows:
                if not row["matched"]:
                    print(row)
    report_path = ROOT / "benchmarks/animation-lifecycle.json"
    if config.write:
        report_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    else:
        saved = json.loads(report_path.read_text(encoding="utf-8"))
        if saved != report:
            raise SystemExit("Recorded observations or host differ. Inspect the source pins, host and observations.")


if __name__ == "__main__":
    main()
