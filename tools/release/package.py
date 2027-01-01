"""Build the complete SaltyUI ZIP and updater TAR, or portable test fixtures."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import io
from pathlib import Path
import re
import subprocess
import tarfile
import zipfile

try:
    import catalog
except ImportError:
    from . import catalog

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "tests/consumer"


SOURCE = re.compile(r"(?:src/[A-Za-z0-9_]+\.blood|native/[A-Za-z0-9_]+\.(?:c|cpp|m|h|inc))")
NOTICES = {"LICENSE", "NOTICE.md", "RUNE-LICENSE", "GPUI-LICENSE", "BLOOD-LICENSE"}


def source_bytes(path):
    # Match .gitattributes even in a checkout with pre-existing CRLF files.
    return path.read_bytes().replace(b"\r\n", b"\n")


def local_files(root):
    text = (root / "package.blood").read_text(encoding="utf-8")
    if "toolchain:" in text:
        raise ValueError("Pin the compiler at workspace level")
    files = {"package.blood": text.encode()}
    for name in ("src", "native"):
        for path in sorted((root / name).iterdir()):
            key = path.relative_to(root).as_posix()
            if SOURCE.fullmatch(key):
                files[key] = source_bytes(path)
    for name, path in {"LICENSE": "LICENSE", "NOTICE.md": "NOTICE.md",
                       "RUNE-LICENSE": "inventory/rune/LICENSE",
                       "GPUI-LICENSE": "inventory/gpui/notices/LICENSE-APACHE",
                       "BLOOD-LICENSE": "tools/toolchain/BLOOD-LICENSE"}.items():
        files[name] = source_bytes(root / path)
    files["NOTICE.md"] = re.sub(
        rb"\]\((?!https://|LICENSE\))",
        b"](https://github.com/KVoltNeon/SaltyUI/blob/main/", files["NOTICE.md"],
    )
    return files


def runtime(files):
    data = io.BytesIO()
    with tarfile.open(mode="w", fileobj=data, format=tarfile.USTAR_FORMAT) as tar:
        for name, content in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return data.getvalue()


def archive(files, compressed=False):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as bundle:
        for name, content in sorted(files.items()):
            item = zipfile.ZipInfo(name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            if compressed:
                item.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(item, content)
    return data.getvalue()


def app_files(version, data):
    digest = sha256(data).hexdigest()
    workspace = source_bytes(TEMPLATES / "workspace.blood.in")
    main = source_bytes(TEMPLATES / "starter.blood.in")
    recipes = source_bytes(TEMPLATES / "recipes.blood.in")
    components = catalog.build_bytes(
        version,
        data,
        {"desk/main.blood": main, "desk/recipes.blood": recipes},
        workspace=workspace,
    )
    return {
        **{f"assets/atlas/{i}.jpg": (ROOT / f"assets/atlas/{i}.jpg").read_bytes() for i in range(7)},
        "assets/Inter.ttc": (ROOT / "assets/Inter.ttc").read_bytes(),
        "assets/Inter-LICENSE.txt": source_bytes(ROOT / "assets/sona/Inter-LICENSE.txt"),
        "assets/atlas/README.md": source_bytes(ROOT / "tools/release/artwork.md"),
        "workspace.blood": workspace,
        "desk/main.blood": main,
        "desk/recipes.blood": recipes,
        "desk/package.blood": source_bytes(TEMPLATES / "package.blood.in"),
        "components.json": components,
        "salty.blood": source_bytes(ROOT / "tools/release/salty.blood.in"),
        "salty.lock": f"{version} {digest}\n".encode(),
        ".salty-cache/" + digest + ".tar": data,
        ".gitignore": b"/salty/\n/.salty-cache/\n/.blood/\n/build/\n/counter\n/counter.exe\n",
        "LICENSE": source_bytes(ROOT / "LICENSE"),
        "README.md": source_bytes(ROOT / "tools/release/starter.md"),
        "AGENTS.md": source_bytes(ROOT / "tools/release/app-agents.md"),
        "tools/recipes.py": source_bytes(ROOT / "tools/release/recipes.py"),
        "tools/compiler_env.py": source_bytes(ROOT / "tools/compiler_env.py"),
        **{f"tools/premium/{name}": source_bytes(ROOT / "tools/premium" / name)
           for name in ("offscreen.py", "scene.blood.in", "bitmap.cpp.in")},
    }


def starter(version, data):
    return archive(app_files(version, data))


def windows(blood, source):
    files = {name: source[name] for name in NOTICES}
    for demo in ("atlas", "motion", "prism", "data", "editor", "workspace", "hello", "gallery", "console", "library", "preferences", "sona"):
        files[demo + ".exe"] = (ROOT / "build/gui" / (demo + ".exe")).read_bytes()
    for i in range(7):
        name = f"assets/atlas/{i}.jpg"
        files[name] = (ROOT / name).read_bytes()
    covers = [f"{i}.png" for i in range(16)]
    for asset in [*covers, "hero.png", "vinyl.png", "InterVariable.ttf",
                  "Inter-LICENSE.txt", "Rune-LICENSE.txt", "README.md"]:
        name = f"assets/sona/{asset}"
        files[name] = (ROOT / name).read_bytes()
    for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"):
        files["BLOOD-" + name] = (blood / name).read_bytes()
    files["Read me.txt"] = source_bytes(ROOT / "tools/release/demos.txt")
    return files


def framework_files():
    # Only committed source belongs in a distribution. Ignore local builds and caches.
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=ROOT, check=True)
    source = subprocess.check_output(["git", "archive", "--format=zip", "-0", "HEAD"], cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(source)) as tree:
        return {item.filename: tree.read(item) for item in tree.infolist() if not item.is_dir()}


def distribution(app, framework, demos):
    files = {"README.md": source_bytes(ROOT / "tools/release/download.md")}
    for folder, contents in (("App", app), ("Framework", framework), ("Windows", demos)):
        files.update({f"{folder}/{name}": data for name, data in contents.items()})
    return archive(files, compressed=True)


def release_version(files):
    return "v" + re.search(r'version: "([^"]+)"', files["package.blood"].decode())[1]


def new_project(target, *, no_git=False):
    """Materialize the same offline workspace as App.zip without a release build."""
    if target.is_symlink():
        raise ValueError(f"refusing symlink at {target}")
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f"destination {target} already exists and is not empty")
    files = local_files(ROOT)
    app = app_files(release_version(files), runtime(files))
    # A failed write should leave an existing empty target reusable. Never
    # recursively remove a workspace that may contain another writer's files.
    with ExitStack() as rollback:
        if not target.exists():
            target.mkdir(parents=True)
            rollback.callback(target.rmdir)
        elif target.is_symlink() or any(target.iterdir()):
            raise FileExistsError(f"destination {target} changed during packaging")
        created = set()
        for name, content in app.items():
            path = target / name
            for folder in reversed(Path(name).parents):
                if folder != Path(".") and folder not in created:
                    (target / folder).mkdir()
                    rollback.callback((target / folder).rmdir)
                    created.add(folder)
            with path.open("xb") as output:
                rollback.callback(path.unlink)
                output.write(content)
        rollback.pop_all()
    root = target.resolve()
    if not no_git and not any((folder / ".git").exists() for folder in (root, *root.parents)):
        try:
            subprocess.run(["git", "init", "-q"], cwd=root, check=False)
        except FileNotFoundError:
            pass  # Git is optional for offline clients.


def make(output, blood=None):
    files = local_files(ROOT)
    version = release_version(files)
    data = runtime(files)
    assets = {f"SaltyUI-{version}.tar": data}
    if blood:
        assets[f"SaltyUI-{version}.zip"] = distribution(
            app_files(version, data), framework_files(), windows(blood, files))
    else:
        # Cross-host fixture for byte comparisons and isolated consumer checks only.
        assets["App.zip"] = starter(version, data)
    output.mkdir(exist_ok=True, parents=True)
    for name, blob in assets.items():
        (output / name).write_bytes(blob)
    sums = "".join(f"{sha256(blob).hexdigest()}  {name}\n" for name, blob in sorted(assets.items()))
    (output / "SHA256SUMS").write_bytes(sums.encode())
    print(sums, end="")
    return version, assets


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Defaults to build/release with --windows or build/portable for tests")
    parser.add_argument("--windows", type=Path, metavar="BLOOD_DIST",
                        help="Bundle the build/gui demos and this BLOOD distribution's notices")
    parser.add_argument("--new", type=Path, metavar="DIR", help="Create an offline app in a new or empty directory")
    parser.add_argument("--no-git", action="store_true", help="Skip repository initialization with --new")
    args = parser.parse_args()
    if args.no_git and not args.new:
        parser.error("--no-git requires --new")
    if args.new:
        if args.output or args.windows:
            parser.error("--new cannot be combined with --output or --windows")
        try:
            new_project(args.new, no_git=args.no_git)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        print(f"Open {args.new} and run 'blood run salty.blood -- offline' followed by 'blood test'.")
    else:
        make(args.output or ROOT / ("build/release" if args.windows else "build/portable"), args.windows)
