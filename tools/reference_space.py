"""Read-only storage preflight for the sibling SaltyUI reference workspace."""
import argparse
import os
from pathlib import Path
import shutil
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
GB = 1_000_000_000
LIMIT = 10 * GB


def windows_long_path(path):
    """Extend an absolute Windows path so cache entries can exceed MAX_PATH."""
    if path.startswith(("\\\\?\\", "\\\\.\\")):
        return path
    return "\\\\?\\UNC\\" + path[2:] if path.startswith("\\\\") else "\\\\?\\" + path


def usage(root):
    """Count allocated bytes where available. Do not follow links or count hard links twice."""
    root = root.resolve()
    if os.name == "nt":
        root = Path(windows_long_path(str(root)))
    pending = [root]
    seen = set()
    total = 0
    while pending:
        path = pending.pop()
        try:
            info = path.lstat()
        except FileNotFoundError:
            if path == root:
                return 0
            raise
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            continue
        if stat.S_ISDIR(info.st_mode):
            pending.extend(path.iterdir())
        elif info.st_nlink > 1 and info.st_ino:
            key = info.st_dev, info.st_ino
            if key in seen:
                continue
            seen.add(key)
        total += info.st_blocks * 512 if hasattr(info, "st_blocks") else info.st_size
    return total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reserve-mb", type=int, default=0, help="expected peak additional MB, including scratch")
    args = parser.parse_args(argv)
    if args.reserve_mb < 0:
        parser.error("--reserve-mb must be nonnegative")
    workspace = ROOT / "SaltyUI-references"
    active = usage(workspace)
    archive = usage(ROOT / "SaltyUI-references-archive")
    free = shutil.disk_usage(workspace if workspace.exists() else ROOT).free
    reserve = args.reserve_mb * 1_000_000
    print(f"Active {active / GB:.3f}/10 GB | archived {archive / GB:.3f} GB | "
          f"combined {(active + archive) / GB:.3f} GB | free {free / GB:.2f} GB")
    if active + reserve >= LIMIT or reserve >= free:
        print("Insufficient headroom. Reduce the batch or clear verified scratch before continuing.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
