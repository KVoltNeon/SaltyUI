"""Test a clean consumer. Run with --published to fetch the real GitHub release."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

import catalog
import package
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compiler_env import child_env

BASE = "https://github.com/KVoltNeon/SaltyUI/releases/download"


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def synthetic_files(tar, version, fake, marker):
    with tarfile.open(fileobj=io.BytesIO(tar), mode="r:") as bundle:
        files = {entry.name: bundle.extractfile(entry).read() for entry in bundle if entry.isfile()}
    files["package.blood"] = files["package.blood"].replace(version[1:].encode(), fake[1:].encode())
    files["src/app.blood"] += marker
    return files


def exercise(root, compiler, published, pinned=False):
    version, assets = package.make(root / "release")
    work = root / "starter"
    with zipfile.ZipFile(root / "release" / "App.zip") as bundle:
        bundle.extractall(work)
    script, lock = work / "salty.blood", work / "salty.lock"
    library = work / "salty"
    orig = lock.read_bytes()
    tar = assets[f"SaltyUI-{version}.tar"]
    cache = work / ".salty-cache" / (sha256(tar).hexdigest() + ".tar")
    check(orig == f"{version} {sha256(tar).hexdigest()}\n".encode(), "Starter pin mismatch")
    check(cache.read_bytes() == tar, "Mismatched archives")
    catalog.verify_starter(work, version, tar)
    env = child_env()

    def blood(*args, refusal=None):
        result = subprocess.run([compiler, *args], cwd=work, env=env, timeout=150,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(result.stdout, end="", flush=True)
        if refusal:
            check(result.returncode and refusal in result.stdout, f"Expected {refusal} from {args}")
        else:
            check(result.returncode == 0, f"Failed {args}")

    def sync(*args, refusal=None):
        blood("run", "salty.blood", "--", *args, refusal=refusal)

    if pinned:
        # Exercise the consumer's committed pin even as the framework advances.
        # Use only the public API that existed at v0.1.0 for the legacy Counter.
        (work / "desk/main.blood").write_bytes(package.source_bytes(package.TEMPLATES / "main.blood.in"))
        (work / "desk/recipes.blood").unlink()
        cache.unlink()
        pin = Path(__file__).with_name("salty.lock").read_bytes()
        lock.write_bytes(pin)
        sync("local", str(package.ROOT))
        sync("sync")
        tag, digest = pin.decode("ascii").split()
        fetched = work / ".salty-cache" / (digest + ".tar")
        check(lock.read_bytes() == pin and sha256(fetched.read_bytes()).hexdigest() == digest,
              "Release pin changed or incorrect archive fetched")
        with tarfile.open(fetched) as bundle:
            expected = {entry.name: bundle.extractfile(entry).read() for entry in bundle}
        staged = {p.relative_to(library).as_posix(): p.read_bytes() for p in library.rglob("*")
                  if p.is_file() and p.name != ".salty-managed"}
        check(staged == expected, "Staged files differ from the pinned release")
        blood("test")
        blood("build", "desk.main", "--release", "-o", "pinned.exe")
        print(f"Consumer release build passed with {tag}")
        return

    if published:
        cache.unlink()
        sync("sync")
        sync("update", version)
        check(cache.read_bytes() == tar and lock.read_bytes() == orig, "Published bytes differ")
    sync("offline")
    blood("check")
    blood("test")
    source = root / "local checkout"
    source.mkdir()
    for folder in ("src", "native"):
        shutil.copytree(package.ROOT / folder, source / folder)
    for name in ("package.blood", "LICENSE", "NOTICE.md"):
        shutil.copyfile(package.ROOT / name, source / name)
    marker = b"\n// Local-only change\n"
    target = library / "src/app.blood"
    initial = target.read_bytes()
    (source / "src/app.blood").write_bytes(initial + marker)
    sync("local", str(source))
    check(target.read_bytes() == initial + marker and lock.read_bytes() == orig, "Local pin drift")
    blood("build", "desk.main", "-o", "local.exe")
    target.write_bytes(initial)
    sync("offline", refusal="Refusing to replace")
    target.write_bytes(initial + marker)
    cache.write_bytes(tar + b"corrupt")
    sync("offline", refusal="SHA-256 mismatch")
    check(lock.read_bytes() == orig and target.read_bytes() == initial + marker, "Failed sync changed client")
    cache.write_bytes(tar)
    sync("sync")
    check(target.read_bytes() == initial and lock.read_bytes() == orig, "Failed to restore the release")
    blood("build", "desk.main", "--release", "-o", "pinned.exe")

    # Two local file:// fixtures exercise update and rollback before any tag goes live.
    # Only the scratch copy can download from this temporary directory.
    mirror = root / "mirror"
    text = script.read_text(encoding="utf-8")
    check(BASE in text and '"=https"' in text, "Release endpoint changed")
    script.write_text(text.replace(BASE, mirror.as_uri()).replace('"=https"', '"=file"'), encoding="utf-8")

    def fixture(tag, data):
        path = mirror / tag
        path.mkdir(parents=True, exist_ok=True)
        name = f"SaltyUI-{tag}.tar"
        (path / name).write_bytes(data)
        (path / "SHA256SUMS").write_bytes(f"{sha256(data).hexdigest()}  {name}\n".encode())

    fake = "v0.99.1"
    files = synthetic_files(tar, version, fake, marker)
    fixture(version, tar)
    fixture(fake, package.runtime(files))
    sync("update", fake)
    check(target.read_bytes() == initial + marker and lock.read_text().startswith(fake + " "), "Update failed")
    blood("check")
    fixture(fake, tar)
    sync("update", fake, refusal="changed checksum")
    sync("update", version)
    check(lock.read_bytes() == orig and target.read_bytes() == initial, "Rollback failed")
    files["../unexpected"] = b"wrong"
    fixture(fake, package.runtime(files))
    sync("update", fake, refusal="archive")
    check(lock.read_bytes() == orig and target.read_bytes() == initial, "Malformed package installed")
    blood("test")
    print("Pinned and local builds, corruption, edited files, upgrade and rollback passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", default="blood")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--published", action="store_true", help="Compare this checkout with its release")
    mode.add_argument("--pinned", action="store_true", help="Build against the committed consumer lock")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="salty-consumer-") as folder:
        exercise(Path(folder).resolve(), args.blood, args.published, args.pinned)
