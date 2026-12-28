"""Build the optional GPUI reference in its own pinned checkout."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT.parent / "SaltyUI-references" / "gpui"
SOURCE = Path(__file__).with_name("premium.rs.in")
EXAMPLE = "salty_premium"


def git(directory, *args):
    return subprocess.check_output(["git", *args], cwd=directory, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--offline", action="store_true", help="Require an existing Cargo package cache.")
    args = parser.parse_args()
    ref = args.reference.resolve(strict=True)
    if ref == ROOT or ROOT in ref.parents:
        parser.error("Use an external GPUI checkout.")
    rev = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8"))["gpui"]["rev"]
    if git(ref, "rev-parse", "HEAD") != rev or git(ref, "status", "--porcelain"):
        parser.error(f"Use a clean GPUI checkout at {rev}.")

    example = ref / "crates/gpui/examples" / (EXAMPLE + ".rs")
    source = SOURCE.read_bytes()
    with example.open("xb") as f:
        f.write(source)
    try:
        cmd = [
            "cargo", "build", "--locked", "--release", "--target-dir", str(ref / "target"),
            "-j", "3", "-p", "gpui", "--example", EXAMPLE,
        ]
        if args.offline:
            cmd.append("--offline")
        subprocess.run(cmd, cwd=ref, check=True)
    finally:
        if example.is_file() and example.read_bytes() == source:
            example.unlink()
    suffix = ".exe" if sys.platform == "win32" else ""
    print((ref / "target/release/examples" / (EXAMPLE + suffix)).resolve(strict=True))


if __name__ == "__main__":
    main()
