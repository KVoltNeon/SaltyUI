"""Controlled experiment with explicit Direct2D software rendering in a scratch copy."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import zipfile

from windows_lights import ROOT, REF, machine, summary, trial
from compiler_env import child_env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", type=Path, default=REF / "blood-0.0.27/bin/blood.exe")
    parser.add_argument("--output", type=Path, default=ROOT / "build/windows-targets.json")
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args()
    if args.rounds <= 0:
        parser.error("Use at least one round.")
    compiler = args.blood.resolve(strict=True)
    revision = "28de8d1ee797e8b5a2ba6e01143be083733fbe33"
    data = {
        "utc": datetime.now(timezone.utc).isoformat(), "machine": machine(),
        "revision": revision, "client": [320, 200], "dpi": 96,
        "compiler": subprocess.check_output([compiler, "--version"], text=True).strip(),
        "binary_sha256": {}, "trials": [],
    }
    with tempfile.TemporaryDirectory(prefix="salty-targets-") as folder:
        stage = Path(folder)
        archive = stage / "sources.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", archive,
                        revision, "--", "package.blood", "src", "examples/hello.blood", "native"],
                       cwd=ROOT, check=True)
        variants = ("default", "software")
        for key in variants:
            root = stage / key
            with zipfile.ZipFile(archive) as source:
                source.extractall(root)
            if key == "software":
                render = root / "native/render_win.cpp"
                text = render.read_text(encoding="utf-8")
                if text.count("D2D1::RenderTargetProperties()") != 1:
                    raise ValueError("Expected exactly one default target call.")
                text = text.replace("D2D1::RenderTargetProperties()",
                                    "D2D1::RenderTargetProperties(D2D1_RENDER_TARGET_TYPE_SOFTWARE)")
                render.write_text(text, encoding="utf-8", newline="\n")
            subprocess.run([compiler, "build", "salty.hello.main", "-o", "lights.exe"], cwd=root, env=child_env(), check=True)
            data["binary_sha256"][key] = hashlib.sha256((root / "lights.exe").read_bytes()).hexdigest()
        for i in range(args.rounds):
            for key in (variants[::-1] if i % 2 else variants):
                record = trial("salty", stage / key / "lights.exe", 0.5, 2)
                record["app"] = key
                print(i + 1, key, record["switch_ms"], flush=True)
                data["trials"].append(record)
                time.sleep(.2)
        data["summary"] = {key: summary(data["trials"], key) for key in variants}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data["summary"], indent=2))


if __name__ == "__main__":
    main()
