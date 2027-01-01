"""Rebuild the same pinned renderer with and without semantic buffer reuse."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from windows_lights import ROOT, REF, machine
from compiler_env import child_env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", type=Path, default=REF / "blood-0.0.30/bin/blood.exe")
    parser.add_argument("--output", type=Path, default=ROOT / "build/windows-frames.json")
    args = parser.parse_args()
    compiler = args.blood.resolve(strict=True)
    revision = "28de8d1ee797e8b5a2ba6e01143be083733fbe33"
    frame_program = ROOT / "benchmarks/frame_profile.blood"
    data = {
        "utc": datetime.now(timezone.utc).isoformat(), "machine": machine(),
        "revision": revision, "warmup_frames": 12, "scope": "BLOOD UI thread within draw() only",
        "compiler": subprocess.check_output([compiler, "--version"], text=True).strip(),
        "binary_sha256": {}, "trials": [],
    }
    with tempfile.TemporaryDirectory(prefix="salty-frames-") as folder:
        stage = Path(folder)
        archive = stage / "sources.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", archive,
                        revision, "--", "package.blood", "src", "native"], cwd=ROOT, check=True)
        with zipfile.ZipFile(archive) as source:
            source.extractall(stage)
        shutil.copyfile(frame_program, stage / "frame_profile.blood")
        variants = ("recreate", "reuse")
        for key in variants:
            if key == "reuse":
                app = stage / "src/app.blood"
                text = app.read_text(encoding="utf-8")
                original = "f.access = AccessibilityTree.new()"
                if text.count(original) != 1:
                    raise ValueError("Expected one frame reset.")
                app.write_text(text.replace(original, "f.access.clear()"), encoding="utf-8", newline="\n")
                service = stage / "src/services.blood"
                method = """
pub fn AccessibilityTree.clear(mut tree: AccessibilityTree) {
    tree.entries.clear()
    tree.strings.clear()
    tree.keys.clear()
    tree.focused = false
}
"""
                service.write_text(service.read_text(encoding="utf-8") + method, encoding="utf-8", newline="\n")
            executable = stage / (key + ".exe")
            subprocess.run([compiler, "build", "salty.frame_profile.main", "-o", executable.name],
                           cwd=stage, env=child_env(), check=True)
            data["binary_sha256"][key] = hashlib.sha256(executable.read_bytes()).hexdigest()
        for i in range(3):
            for key in (variants[::-1] if i % 2 else variants):
                result = json.loads(subprocess.check_output([stage / (key + ".exe")], cwd=stage))
                print(key, result, flush=True)
                data["trials"].append({"mode": key, **result})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
