"""Exercise a historical starter upgrade and byte-for-byte rollback before publication.

With --candidate DIR --sha256 HEX, use the public starter and a specific
local distribution, then fetch the published rollback from a cold cache.
With --published, keep the original updater and fetch both releases from GitHub.
Without arguments, rebuild both ends and run entirely on a local file mirror.
"""
import argparse
from hashlib import sha256
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import zipfile

import package
from verify import BASE, check
from compiler_env import child_env

# Published runtime and starter SHA-256 pairs, independent of the download route.
BASELINES = {
    "v0.5.0": ("3d25e06c1b02923cca61e422ef2f10d36859f6ccbaf6583c4acae997483e8cf5",
               "e6d3d8315ba4e9db72c4b35fcd115f03939759d7a4290eb9302b032b6255abaf"),
    "v0.4.0": ("349b2b809133f44dc50dd4a88767508cefdf038dc0b94ad81fabba6e13e420f7",
               "a1a3f1d3a23e2f94526ae05f06ffdb0bcd09d9fdd71af3e4e6dfd92f85c7efa8"),
    "v0.3.0": ("bdc7e1e3dcd83b9e5a6ac9e1a8e5ce1d06e2b3c626a8b9a98bd095d8f029b249",
               "35fd907191f505e58d38e4e6cca59497f07213840f4dd939b6cda48ea92a1742"),
    "v0.2.0": ("bcd44ae712d423aa05168259ecbea20dc69470378a9d6c75ca539ed4ab5d2446",
               "906298075327581edffa59b48121f2f608eddc67551d79558a50fbad363ab1a2"),
}
CURRENT = "v0.5.1"
COMPLETE_ZIPS = {"v0.5.0", "v0.4.0"}
TOOLCHAINS = {"v0.5.0": "0.0.27", "v0.4.0": "0.0.26", "v0.3.0": "0.0.25", "v0.2.0": "0.0.25"}


def stage_candidate(directory, digest, mirror):
    """Copy just the verified TAR and its manifest, leaving the distribution alone."""
    name = f"SaltyUI-{CURRENT}.tar"
    data = (directory / name).read_bytes()
    check(sha256(data).hexdigest() == digest, f"Wrong local digest for {name}")
    sums = (directory / "SHA256SUMS").read_bytes()
    entries = [line.split() for line in sums.decode("ascii").splitlines()]
    check([e for e in entries if e and e[-1] == name] == [[digest, name]],
          f"Missing, ambiguous or inconsistent SHA256SUMS entry for {name}")
    target = mirror / CURRENT
    target.mkdir(parents=True)
    (target / name).write_bytes(data)
    (target / "SHA256SUMS").write_bytes(sums)
    print(f"Verified local {name} {digest}", flush=True)


def published_starter(root, old):
    starter_sha = BASELINES[old][1]
    name = f"SaltyUI-{old}.zip" if old in COMPLETE_ZIPS else f"SaltyUI-Starter-{old}.zip"
    path = root / name
    subprocess.run(["curl", "-q", "--proto", "=https", "--proto-redir", "=https",
                    "-fsSL", "--max-time", "90", "-o", str(path), f"{BASE}/{old}/{name}"],
                   check=True, timeout=100)
    check(sha256(path.read_bytes()).hexdigest() == starter_sha, "Unexpected published starter")
    print(f"Verified published {name} {starter_sha}", flush=True)
    return path


def historical_starter(root, mirror, old):
    old_sha = BASELINES[old][0]
    prior = root / "source"
    archive = root / "tag.zip"
    extra = ["assets/atlas"] if old in COMPLETE_ZIPS else []
    if old == "v0.5.0":
        extra.extend(["assets/Inter.ttc", "assets/sona/Inter-LICENSE.txt", "upstream.lock.json",
                      "tools/compiler_env.py", "tools/premium/offscreen.py",
                      "tools/premium/scene.blood.in", "tools/premium/bitmap.cpp.in"])
    subprocess.run(["git", "archive", "--format=zip", "-o", str(archive), old, "--",
                    "tools/release", "tests/consumer", "tools/toolchain/BLOOD-LICENSE",
                    "inventory/rune/LICENSE", "inventory/gpui/notices/LICENSE-APACHE",
                    *extra,
                    "package.blood", "src", "native", "LICENSE", "NOTICE.md"], cwd=package.ROOT, check=True)
    with zipfile.ZipFile(archive) as z:
        z.extractall(prior)
    subprocess.run([os.sys.executable, "-B", "tools/release/package.py", "--output", str(mirror / old)],
                   cwd=prior, check=True)
    old_tar = mirror / old / f"SaltyUI-{old}.tar"
    check(sha256(old_tar.read_bytes()).hexdigest() == old_sha, "Unexpected historical package")
    return mirror / old / ("App.zip" if old in COMPLETE_ZIPS else f"SaltyUI-Starter-{old}.zip")


def migrate_workspace(workspace, old):
    """Change only the compiler pin in the scratch client."""
    original = workspace.read_bytes()
    old_pin = f'toolchain: "{TOOLCHAINS[old]}"'.encode()
    check(original.count(b"toolchain:") == 1 and old_pin in original, "Unexpected starter toolchain")
    migrated = original.replace(old_pin, b'toolchain: "0.0.30"')
    workspace.write_bytes(migrated)
    return migrated


def verify_install(work, version, digest):
    lock = (work / "salty.lock").read_bytes()
    check(lock == f"{version} {digest}\n".encode(), f"Unexpected lock for {version}")
    data = (work / ".salty-cache" / f"{digest}.tar").read_bytes()
    check(sha256(data).hexdigest() == digest, f"Unexpected cached library for {version}")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as bundle:
        expected = {entry.name: sha256(bundle.extractfile(entry).read()).digest() for entry in bundle}
    library = work / "salty"
    files = {p.relative_to(library).as_posix(): sha256(p.read_bytes()).digest()
             for p in library.rglob("*") if p.is_file()}
    check(".salty-managed" in files and {k: v for k, v in files.items() if k != ".salty-managed"} == expected,
          f"Staged contents differ from {version} package")
    print(f"Verified {len(expected)} staged files for {version} {digest}", flush=True)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-version", choices=BASELINES, default="v0.5.0")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--candidate", type=Path, metavar="DIR", help=f"Local {CURRENT} distribution")
    source.add_argument("--published", action="store_true", help="Test both public release downloads")
    parser.add_argument("--sha256", metavar="HEX", help=f"Expected {CURRENT} library SHA-256")
    parser.add_argument("--blood", default="blood")
    args = parser.parse_args()
    if (args.candidate is None) != (args.sha256 is None):
        parser.error("--candidate and --sha256 must be supplied together")
    old = args.from_version
    old_sha = BASELINES[old][0]
    env = child_env()
    scratch = package.ROOT / "build/upgrade-051"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rollback-", dir=scratch) as folder:
        root = Path(folder).resolve()
        mirror = root / "mirror"
        if args.published:
            starter = published_starter(root, old)
            current = CURRENT
            digest = sha256(package.runtime(package.local_files(package.ROOT))).hexdigest()
        elif args.candidate:
            current, digest = CURRENT, args.sha256
            stage_candidate(args.candidate, digest, mirror)
            starter = published_starter(root, old)
        else:
            starter = historical_starter(root, mirror, old)
            current, assets = package.make(mirror / "candidate")
            (mirror / "candidate").rename(mirror / current)
            digest = sha256(assets[f"SaltyUI-{current}.tar"]).hexdigest()
        work = root / "counter"
        with zipfile.ZipFile(starter) as z:
            if "App/workspace.blood" in z.namelist():
                z.extractall(work, [n for n in z.namelist() if n.startswith("App/")])
                work = work / "App"
            else:
                z.extractall(work)
        workspace = work / "workspace.blood"
        migrated = migrate_workspace(workspace, old)
        script = work / "salty.blood"
        updater = script.read_bytes()
        text = updater.decode("utf8")
        check(BASE in text and '"=https"' in text, "Unexpected updater")
        local = text.replace(BASE, mirror.as_uri()).replace('"=https"', '"=file"').encode()
        lock = work / "salty.lock"
        original = lock.read_bytes()
        check(original == f"{old} {old_sha}\n".encode(), "Unexpected starter lock")
        app = work / "desk/main.blood"
        counter = app.read_bytes()

        def run(*command):
            subprocess.run([args.blood, *command], cwd=work, env=env, timeout=180, check=True)

        run("run", "salty.blood", "--", "offline")
        before = verify_install(work, old, old_sha)
        run("test")
        # Only the throwaway updater uses file:// to fetch the unpublished TAR.
        if not args.published:
            script.write_bytes(local)
        run("run", "salty.blood", "--", "update", current)
        verify_install(work, current, digest)
        run("run", "salty.blood", "--", "offline")
        verify_install(work, current, digest)
        run("test")
        run("build", "desk.main", "--release", "-o", "updated.exe")
        if args.candidate:
            script.write_bytes(updater)
        # Force update to actually retrieve the old TAR, even on a local mirror.
        (work / ".salty-cache" / f"{old_sha}.tar").unlink()
        run("run", "salty.blood", "--", "update", old)
        after = verify_install(work, old, old_sha)
        check(original == lock.read_bytes() and before == after, "Rollback did not restore all files")
        check(app.read_bytes() == counter, "Counter source changed during update")
        check(workspace.read_bytes() == migrated, "Update changed the client's compiler pin")
        run("test")
        route = "public starter and public rollback" if args.candidate else "local mirror"
        if args.published:
            check(script.read_bytes() == updater, "Published updater changed")
            route = "both public releases"
        print(f"PASS {old} -> {current} -> {old} ({route}), restored {len(before)} files including manifest")


if __name__ == "__main__":
    main()
