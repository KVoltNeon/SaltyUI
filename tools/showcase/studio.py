"""Build the desktop demo collection and replay its visual tests on Windows or Linux."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools/premium"))
from offscreen import stage_renderer
sys.path.insert(0, str(ROOT / "tools"))
from check_changed import parse_blood_test_summary

# Display name, wide and compact dimensions, action key, interaction.
CASES = {
    "atlas": ("Atlas", 1200, 800, 400, 740, 101, "Open the lake photograph"),
    "hello": ("Daybreak", 520, 360, 360, 300, 1, "Turn on the light"),
    "console": ("Pelagic", 980, 620, 380, 550, 21, "Filter pending recordings"),
    "counter": ("Framebook", 430, 552, 354, 480, 1, "Switch the theme"),
    "library": ("Sonora", 1100, 760, 400, 665, 9, "View the queue"),
    "workspace": ("Solstice", 968, 628, 410, 610, 102, "Inspect lighting output"),
    "motion": ("Counterpoint", 1050, 650, 724, 504, 3, "Step forward"),
    "editor": ("Folio", 830, 575, 368, 368, 3, "Start a new note"),
    "prism": ("Prism", 1180, 760, 820, 746, 21, "Shape a helix"),
    "preferences": ("Folio Reader", 1120, 790, 760, 690, 21, "Select the dark edition"),
    "gallery": ("Facet", 1040, 710, 836, 670, 2, "Explore the motion controls"),
    "data": ("Parallax", 960, 670, 386, 420, 2, "Sort the survey"),
}
TIMES = [0, 16, 140, 220, 280, 420, 1100, 0]


def run(args, cwd, **kwargs):
    return subprocess.run(args, cwd=cwd, check=True, timeout=180, **kwargs)


def check_tests(output, expected):
    valid, counts, error = parse_blood_test_summary(output)
    if not valid:
        raise ValueError(error)
    if counts["picked"] != expected or counts.get("skipped") != 0:
        raise ValueError(f"Expected all {expected} studio tests, got {counts['summary']}")


def capture(blood, app, source, tests, dest, work):
    name, w, h, cw, ch, key, interaction = CASES[app]
    stage_renderer(work, w, h)
    shutil.copyfile(ROOT / "examples/studio/shared.blood", work / "shared.blood")
    shutil.copytree(ROOT / "assets/atlas", work / "assets/atlas")
    driver = (HERE / "studio.blood.in").read_text(encoding="utf8")
    for token, value in dict(W=w, H=h, CW=cw, CH=ch, KEY=key).items():
        driver = driver.replace("@" + token + "@", str(value))
    (work / "app.blood").write_text(source.split("pub fn main()")[0] + driver, encoding="utf8")
    # The bitmap driver is a different workspace from the caller's package.
    env = os.environ.copy()
    env.pop("BLOOD_DB", None)
    run([blood, "build", f"salty.studio.{app}.main", "-o", "sample.exe"], work, env=env)
    result = run([work / "sample.exe"], work, stdout=subprocess.PIPE)
    trees = [json.loads(line) for line in result.stdout.splitlines()]
    raw = work / "frames.bgra"
    if len(trees) != len(TIMES) or raw.stat().st_size != w*h*4*len(TIMES):
        raise ValueError(f"{app} incomplete replay")
    samples = []
    for i, (ms, tree) in enumerate(zip(TIMES, trees)):
        if tree["time_ns"] != 1000000000 + ms*1000000:
            raise ValueError(f"{app} clock mismatch at {ms}")
        compact = i == len(TIMES)-1
        width, height = (cw, ch) if compact else (w, h)
        if not tree["nodes"]:
            raise ValueError(f"{app} missing accessible controls")
        samples.append(dict(image=f"{app}-{i}.png", width=width, height=height, ms=ms, tree=tree))
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra",
         "-s", f"{w}x{h}", "-i", raw, "-filter_complex",
         f"split[full][small];[full]trim=end_frame=7[wide];[small]trim=start_frame=7,crop={cw}:{ch}:0:0[narrow]",
         "-map", "[wide]", "-start_number", "0", "-pix_fmt", "rgb24", dest / f"{app}-%d.png",
         "-map", "[narrow]", "-frames:v", "1", "-update", "1", "-pix_fmt", "rgb24", dest / f"{app}-7.png"], work)
    if len({(dest / s["image"]).read_bytes() for s in samples[:-1]}) < 2:
        raise ValueError(f"{app} replay had no visible change")
    report = dict(id=app, name=name, interaction=interaction, tests=tests, samples=samples,
                  executable=app + ".exe" if os.name == "nt" else "./" + app, host=sys.platform,
                  sha256=hashlib.sha256(source.encode()).hexdigest())
    (dest / f"{app}.json").write_text(json.dumps(report, ensure_ascii=False), encoding="utf8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apps", nargs="*", help="App names, default all")
    parser.add_argument("--out", type=Path, default=ROOT / "build/studio")
    parser.add_argument("--blood", default="blood")
    parser.add_argument("--review", action="store_true", help="Run tests and render the review")
    args = parser.parse_args()
    apps = args.apps or list(CASES)
    if set(apps) - CASES.keys():
        parser.error("Choose from " + ", ".join(CASES))
    blood = shutil.which(args.blood)
    if not blood:
        parser.error("Use BLOOD 0.0.26 on PATH or specify --blood")
    if os.name == "nt" and not shutil.which("llvm-objcopy"):
        parser.error("Windows builds require llvm-objcopy on PATH")
    if os.name != "nt" and not (sys.platform == "linux" and sys.byteorder == "little"):
        parser.error("Use Windows or little-endian Linux")
    if args.review and not shutil.which("ffmpeg"):
        parser.error("FFmpeg is required for --review")
    dest = args.out.resolve()
    dest.mkdir(exist_ok=True, parents=True)
    shutil.copytree(ROOT / "assets/atlas", dest / "assets/atlas", dirs_exist_ok=True)
    sources = {app: ROOT / "examples/studio" / (app + ".blood") for app in apps}
    if args.review:
        texts = {app: path.read_text(encoding="utf8") for app, path in sources.items()}
        tests = {app: re.findall(r'^test "([^"]+)"', text, re.MULTILINE) for app, text in texts.items()}
        for app, names in tests.items():
            if not names:
                raise ValueError(f"{app} has no behavioral test")
        result = subprocess.run([blood, "test", *sources.values()], cwd=ROOT, timeout=180,
                                stdout=subprocess.PIPE, encoding="utf8", errors="replace")
        print(result.stdout, end="", flush=True)
        result.check_returncode()
        check_tests(result.stdout, sum(map(len, tests.values())))
    reports = []
    for app in sources:
        print("Building", app, flush=True)
        with tempfile.TemporaryDirectory(dir=dest, ignore_cleanup_errors=True) as folder:
            work = Path(folder)
            binary = work / "app.exe" if os.name == "nt" else dest / app
            run([blood, "build", f"salty.studio.{app}.main", "-o", binary], ROOT)
            if os.name == "nt":
                run(["llvm-objcopy", "--subsystem=windows", binary, dest / (app + ".exe")], ROOT)
            if args.review:
                reports.append(capture(blood, app, texts[app], tests[app], dest, work))
    if args.review:
        template = (HERE / "studio.html").read_text(encoding="utf8")
        payload = json.dumps(reports, ensure_ascii=False).replace("<", r"\u003c")
        (dest / "index.html").write_text(template.replace("@DATA@", payload), encoding="utf8")


if __name__ == "__main__":
    main()
