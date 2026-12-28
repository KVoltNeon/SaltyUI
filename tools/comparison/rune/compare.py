"""Differential test of the real rune-motion library and the standalone BLOOD track."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REFS = ROOT.parent / "SaltyUI-references"
TESTS = ROOT / "tests/rune_parity_tests.blood"
REPORT = ROOT / "benchmarks/rune-motion.json"
PINS = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8"))
PRESETS = {"ease": "Ease", "ease_in": "EaseIn", "ease_out": "EaseOut", "ease_in_out": "EaseInOut",
           "enter": "Enter", "exit": "Exit", "overshoot": "Overshoot", "draw_on": "DrawOn"}


def output(cwd, *args):
    return subprocess.check_output(list(map(str, args)), cwd=cwd, encoding="utf-8").strip()


def run_rune(ref, tmp):
    if output(ref, "git", "rev-parse", "HEAD") != PINS["rune"]["rev"] or output(ref, "git", "status", "--porcelain"):
        raise SystemExit("Use a clean, pinned Rune checkout outside the SaltyUI repository")
    compiler = output(ref, "rustc", "--version")
    if not compiler.startswith("rustc 1.99.1 "):
        raise SystemExit("Use the compiler pinned in Rune's rust-toolchain.toml")
    opts = ["--edition=2024", "-O", "-L", str(tmp)]
    if os.name == "nt":
        opts += ["-C", "linker=rust-lld"]
    for name in ("rune-alloc", "rune-motion"):
        crate = name.replace("-", "_")
        target = tmp / f"lib{crate}.rlib"
        output(ref, "rustc", *opts, "--crate-type=rlib", "--crate-name", crate, f"crates/{name}/src/lib.rs", "-o", target)
        opts += ["--extern", f"{crate}={target}"]
    source = tmp / "reference.rs"
    shutil.copyfile(HERE / "motion.rs.in", source)
    binary = tmp / ("reference.exe" if os.name == "nt" else "reference")
    output(ref, "rustc", *opts, source, "-o", binary)
    return compiler, output(tmp, binary)


def run_blood(blood, tmp):
    compiler = output(tmp, blood, "--version")
    if PINS["blood"]["version"] not in compiler:
        raise SystemExit("Use the pinned BLOOD compiler")
    (tmp / "package.blood").write_text('Package { name: "salty", toolchain: "0.0.25", entry: "salty.main" }\n', encoding="utf-8")
    shutil.copyfile(ROOT / "src/motion.blood", tmp / "motion.blood")
    shutil.copyfile(HERE / "motion.blood.in", tmp / "main.blood")
    binary = tmp / ("actual.exe" if os.name == "nt" else "actual")
    output(tmp, blood, "build", "salty.main", "--release", "-o", binary)
    return compiler, output(tmp, binary)


def parse(text):
    result = {}
    for line in text.splitlines():
        group, ns, x, v, moving = line.split()
        key = (group, int(ns))
        assert key not in result
        result[key] = [struct.unpack("!f", int(bits).to_bytes(4, "big"))[0] for bits in (x, v)] + [bool(int(moving))]
    return result


def compare(reference, blood):
    if list(reference) != list(blood) or len(reference) != 114:
        raise SystemExit("Fixture case list mismatch")
    rows = []
    for (group, ns), (x, v, moving) in reference.items():
        ax, av, active = blood[group, ns]
        dx, dv = abs(x-ax), abs(v-av)
        if group in PRESETS:
            verdict = "pass" if dx < 1e-5 and dv < 1e-4 else "fail"
        elif group == "linear":
            # Easing slope is not terminal velocity. Compare slope only before the end.
            verdict = "pass" if dx == 0 and (ns == 10**9 or dv == 0) else "fail"
        else:
            matched = dx < 1e-4 and dv < 1e-3
            if group not in ("critical", "under", "over"):
                matched &= active == moving
            verdict = "pass" if matched else "fail"
        row = dict(case=group, time_ns=ns, rune_position=x, blood_position=ax,
                   rune_velocity=v, blood_velocity=av, abs_position_error=dx, abs_velocity_error=dv,
                   verdict=verdict)
        if group == "linear" or group in PRESETS:
            row["rune_slope"] = row.pop("rune_velocity")
            if group == "linear" and ns == 10**9:
                row.pop("abs_velocity_error")
        elif group not in ("critical", "under", "over"):
            row.update(rune_active=moving, blood_active=active)
        rows.append(row)
    return rows


def render_tests(rows):
    tests = (HERE / "golden.blood.in").read_text(encoding="utf-8")
    samples, linear, curves = [], [], []
    bounce = {"critical": 0.0, "under": 0.5, "over": -0.5}
    for row in rows:
        case = row["case"]
        if case == "linear":
            linear.append(f'{row["rune_position"]}f32')
        elif case in PRESETS:
            curves.append(f'        (Easing.{PRESETS[case]}, {row["time_ns"]}u64, '
                          f'{row["rune_position"]}f32, {row["rune_slope"]}f32),')
        elif case in bounce:
            samples.append(f'        ({bounce[case]}f32, {row["time_ns"]}u64, '
                           f'{row["rune_position"]}f32, {row["rune_velocity"]}f32),')
        else:
            tests = tests.replace(f"@{case.upper()}@", f'{row["rune_position"]}, {row["rune_velocity"]}')
    return (tests.replace("@REV@", PINS["rune"]["rev"])
            .replace("@LINEAR@", ", ".join(linear))
            .replace("@CURVES@", "\n".join(curves))
            .replace("@SAMPLES@", "\n".join(samples)))


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--rune", type=Path, default=REFS / "rune")
    args.add_argument("--blood", default=os.environ.get("BLOOD", "blood"))
    args.add_argument("--write", action="store_true", help="Refresh checked-in evidence")
    config = args.parse_args()
    ref = config.rune.resolve()
    if ref.is_relative_to(ROOT):
        raise SystemExit("Keep reference builds outside the repository")
    with TemporaryDirectory(dir=ref.parent, prefix="rune-motion-") as directory:
        tmp = Path(directory)
        rustc, reference = run_rune(ref, tmp)
        blood, actual = run_blood(config.blood, tmp)
    rows = compare(parse(reference), parse(actual))
    report = dict(
        platform=platform.platform(), arch=platform.machine(), rustc=rustc, blood=blood,
        rune_revision=PINS["rune"]["rev"],
        motion_sha256_lf=hashlib.sha256((ROOT / "src/motion.blood").read_text(encoding="utf-8").encode()).hexdigest(),
        scope="Linear progress and pre-settlement slopes, eight named cubic curves, sampled unit springs, one interrupted scalar track",
        tolerance="Linear exact. Cubic progress error < 0.00001 and slope error < 0.0001. Spring and track absolute position error < 0.0001 and velocity error < 0.001. Track activity exact.",
        exclusions="At one second linear slope is 1 while a completed BLOOD track is stationary. No custom cubic curves, steps, piecewise tables, general settlement thresholds or performance measurements.",
        counts=dict(Counter(row["verdict"] for row in rows)), samples=rows)
    print(report["counts"])
    for row in rows:
        if row["verdict"] != "pass":
            print(row)
    if any(row["verdict"] == "fail" for row in rows):
        raise SystemExit("Motion comparison failed")
    if config.write:
        REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
        TESTS.write_text(render_tests(rows), encoding="utf-8", newline="\n")
    else:
        saved = json.loads(REPORT.read_text(encoding="utf-8"))
        if saved["rune_revision"] != report["rune_revision"] or saved["motion_sha256_lf"] != report["motion_sha256_lf"]:
            raise SystemExit("Source pins or motion implementation changed. Recheck the report.")
        if all(saved[key] == report[key] for key in ("platform", "arch", "rustc", "blood")) and saved != report:
            raise SystemExit("Same-platform results differ from the checked-in report. Investigate before refreshing.")
        if TESTS.read_text(encoding="utf-8") != render_tests(saved["samples"]):
            raise SystemExit("Golden tests do not correspond to the recorded Rune samples")


if __name__ == "__main__":
    main()
