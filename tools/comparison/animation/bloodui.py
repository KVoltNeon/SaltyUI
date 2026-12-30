"""Build an isolated two-library BLOOD clock fixture. No Rust or native UI."""
from pathlib import Path
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from compiler_env import child_env
REFS = ROOT.parent / "SaltyUI-references"
BLOODUI = REFS / "BloodUI"
PIN = "8e129c536e8def87f799469c1e4cc00bcd188736"


def run(cwd, *cmd):
    env = child_env()
    return subprocess.check_output(list(map(str, cmd)), cwd=cwd, env=env, text=True).strip()


def sample(tmp):
    if run(BLOODUI, "git", "rev-parse", "HEAD") != PIN or run(BLOODUI, "git", "status", "--porcelain"):
        raise SystemExit(f"Expected clean BloodUI at {PIN}")
    compiler = shutil.which(os.environ.get("BLOOD", "blood"))
    if not compiler or not run(tmp, compiler, "--version").startswith("blood 0.0.27 "):
        raise SystemExit("Expected BLOOD 0.0.27")
    print(platform.platform(), platform.machine(), run(tmp, compiler, "--version"))
    (tmp / "workspace.blood").write_text(
        'Workspace { members: ["salty", "bloodui", "sample"], toolchain: "0.0.27" }\n')
    for name in ["salty", "bloodui", "sample"]:
        (tmp / name).mkdir()
    for name, files in {"salty": [ROOT / "src/motion.blood", ROOT / "src/timeline.blood"],
                        "bloodui": [BLOODUI / "animation.blood"]}.items():
        (tmp / name / "package.blood").write_text(f'Package {{ name: "{name}" }}\n')
        for file in files:
            shutil.copyfile(file, tmp / name / file.name)
    (tmp / "sample/package.blood").write_text("""
Package {
    name: "sample"
    entry: "sample.main"
    deps: [
        Dep { name: "salty", source: .Path { path: "../salty" } }
        Dep { name: "bloodui", source: .Path { path: "../bloodui" } }
    ]
}
""")
    shutil.copyfile(HERE / "bloodui.blood.in", tmp / "sample/main.blood")
    binary = tmp / ("clock.exe" if os.name == "nt" else "clock")
    run(tmp, compiler, "build", "sample.main", "--release", "-o", binary)
    return run(tmp, binary)


def main():
    with tempfile.TemporaryDirectory(dir=REFS, prefix="bloodui-clock-") as path:
        trace = sample(Path(path))
    results = {"bloodui": {}, "salty": {}}
    batches = {"bloodui": {}, "salty": {}}
    for line in trace.splitlines():
        who, case, time, x, attr = line.split()
        if case == "time":
            batches[who][int(time)] = (int(x), float(attr))
        else:
            results[who][case, int(time)] = (float(x), attr)
    if results["bloodui"].keys() != results["salty"].keys() or len(results["salty"]) != 48:
        raise SystemExit("Case set mismatch")
    error = 0.
    differences = {}
    for case, (ref, done) in results["bloodui"].items():
        actual, complete = results["salty"][case]
        if done != complete or abs(ref - actual) > 1e-6:
            differences[case] = (ref, done, actual, complete)
        else:
            error = max(error, abs(ref - actual))
    expected = {("instant", t): (0., "false", 1., "true") for t in (0, 39)}
    if differences != expected:
        raise SystemExit(f"Unexpected clock differences: {differences}")
    print(f"46 of 48 progress and completion samples agree. Maximum error on those pairs {error}")
    print("Zero duration during delay (BloodUI then SaltyUI)", differences)
    for case in ("linear", "quadratic", "repeat", "instant"):
        print(case, [results["salty"][case, ms] for ms in (40, 140, 240, 440)])
    for i in range(13):
        if abs(batches["bloodui"][i][1] - batches["salty"][i][1]) > 0.01:
            raise SystemExit("Sampling checksum mismatch")
    for name in batches:
        samples = [batches[name][i][0] / 200000 for i in range(1, 13)]
        print(f"{name} median {statistics.median(samples):.3f} ns/sample, range {min(samples):.3f}..{max(samples):.3f}")


if __name__ == "__main__":
    main()
