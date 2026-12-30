"""Measure opted-in inspection in a staged BLOOD release build without a window."""
import argparse
import hashlib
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
FIXTURE = Path(__file__).with_name("inspection.blood.in")


def measure(directory, compiler):
    for folder in ("src", "native"):
        shutil.copytree(ROOT/folder, directory/folder)
    shutil.copy2(ROOT/"package.blood", directory)
    shutil.copy2(FIXTURE, directory/"inspection.blood")
    digest = hashlib.sha256()
    for source in sorted(directory.rglob("*")):
        if source.is_file():
            digest.update(source.relative_to(directory).as_posix().encode() + b"\0")
            digest.update(source.read_bytes().replace(b"\r\n", b"\n"))
    print("Staged package and fixture SHA-256", digest.hexdigest(), flush=True)
    exe = directory/("probe.exe" if os.name == "nt" else "probe")
    env = child_env()
    if platform.machine().lower() in ("x86_64", "amd64"):
        env["BLOOD_CPU"] = "x86-64"
    subprocess.run([compiler, "build", "salty.inspection_cost.main", "--release", "-o", exe.name],
                   cwd=directory, env=env, check=True)
    return subprocess.check_output([exe], cwd=directory, text=True, timeout=60).splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", default="blood", help="path to BLOOD 0.0.27")
    args = parser.parse_args()
    compiler = shutil.which(args.blood)
    if not compiler:
        parser.error("Pass --blood with the path to BLOOD 0.0.27")
    version = subprocess.check_output([compiler, "--version"], text=True).strip()
    if not version.startswith("blood 0.0.27 "):
        parser.error(version)
    (ROOT/"build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT/"build", prefix="inspection-") as tmp:
        lines = measure(Path(tmp), compiler)
    print(version, platform.platform(), platform.machine())
    modes = {"disabled": [], "enabled": [], "snapshot": []}
    expected = None
    for line in lines:
        mode, *fields = line.split()
        count, elapsed, allocations, size, commands, entries, nodes = map(int, fields)
        if expected is None:
            expected = count, commands, entries
        if expected != (count, commands, entries) or nodes != (0 if mode == "disabled" else 10):
            raise ValueError(f"Inconsistent scene or inspection counts: {line}")
        modes[mode].append((elapsed/count, allocations/count, size/count))
    if expected is None:
        raise ValueError("No samples")
    print(f"{count} operations per sample, {commands} commands, {entries} accessibility entries")
    print("Median of six sample means per operation (ns, heap allocations, allocated bytes)")
    for mode, samples in modes.items():
        if len(samples) != 6:
            raise ValueError(f"Incomplete {mode} samples")
        ns, calls, size = map(statistics.median, zip(*samples))
        times = [sample[0] for sample in samples]
        print(f"{mode:10} {ns:9.1f} {calls:5g} {size:8g}   sample range {min(times):.1f} to {max(times):.1f} ns")


if __name__ == "__main__":
    main()
