"""Build isolated Windows probes for image rendering and SVG path recording."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from compiler_env import child_env


def run(compiler, folder, mode):
    # BLOOD omits tests/ entries from the program build. Stage the two probes
    # outside the checkout. The numeric comparison edits only this temporary copy.
    for name in ("package.blood", "blood-lint.json"):
        shutil.copy2(ROOT / name, folder)
    for name in ("native", "src"):
        shutil.copytree(ROOT / name, folder / name)
    for name in ("profile", "paint_probe", "cache_probe", "diagnostic"):
        shutil.copy2(HERE / (name + ".blood.in"), folder / (name + ".blood"))
    env = child_env()

    def blood(*args):
        subprocess.run([str(compiler), *args], cwd=folder, check=True, env=env, timeout=180)

    blood("--version")
    blood("check")
    blood("lint")
    if mode != "timings":
        from windows import probe, probe_cache
        blood("build", "salty.paint_probe.main", "-o", "paint_probe.exe")
        blood("build", "salty.cache_probe.main", "-o", "cache_probe.exe")
        for target in ("default", "software"):
            with TemporaryDirectory(prefix="salty-colors-") as assets:
                probe(folder / "paint_probe.exe", Path(assets), target)
            with TemporaryDirectory(prefix="salty-cache-") as assets:
                probe_cache(folder / "cache_probe.exe", Path(assets), target)
        for font in ("sona/InterVariable.ttf", "Inter.ttc"):
            with TemporaryDirectory(prefix="salty-font-") as assets:
                shutil.copy2(ROOT / "assets" / font, assets)
                probe(folder / "paint_probe.exe", Path(assets), "software")
    if mode == "pixels":
        return
    blood("build", "salty.path_profile.main", "-o", "digits.exe")
    path = folder / "src" / "premium.blood"
    text = path.read_text(encoding="utf-8")
    start = text.index("    // Most operands in small icon view boxes")
    stop = text.index("    let number: Option<f32> = try std.num.parse_f32", start)
    path.write_text(text[:start] + text[stop:], encoding="utf-8")
    blood("build", "salty.path_profile.main", "-o", "general.exe")
    for pair in range(8):
        variants = ("digits", "general") if pair % 2 else ("general", "digits")
        for variant in variants:
            data = json.loads(subprocess.check_output(
                [str(folder / (variant + ".exe"))], cwd=folder, timeout=20))
            print(json.dumps(dict(pair=pair, variant=variant, **data)))
            assert data["frames"] == 10000 and data["paths_per_frame"] == 9
            assert data["heap_allocs"] == 0 and data["heap_bytes"] == 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--mode", choices=("both", "timings", "pixels"), default="both")
    options = parser.parse_args()
    with TemporaryDirectory(prefix="salty-render-") as work:
        run(options.compiler.resolve(strict=True), Path(work), options.mode)
