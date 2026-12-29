"""Produce a runtime archive, standalone starter and optional Windows gallery."""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import re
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


def starter(version, data):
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
    return archive({
        **{f"assets/atlas/{i}.jpg": (ROOT / f"assets/atlas/{i}.jpg").read_bytes() for i in range(7)},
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
    })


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
    return archive(files, compressed=True)


def make(output, blood=None):
    files = local_files(ROOT)
    version = "v" + re.search(r'version: "([^"]+)"', files["package.blood"].decode())[1]
    data = runtime(files)
    assets = {f"SaltyUI-{version}.tar": data, f"SaltyUI-Starter-{version}.zip": starter(version, data)}
    if blood:
        assets[f"SaltyUI-Demos-{version}-windows-x64.zip"] = windows(blood, files)
    output.mkdir(exist_ok=True, parents=True)
    for name, blob in assets.items():
        (output / name).write_bytes(blob)
    sums = "".join(f"{sha256(blob).hexdigest()}  {name}\n" for name, blob in sorted(assets.items()))
    (output / "SHA256SUMS").write_bytes(sums.encode())
    print(sums, end="")
    return version, assets


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/release")
    parser.add_argument("--windows", type=Path, metavar="BLOOD_DIST",
                        help="Bundle the build/gui demos and this BLOOD distribution's notices")
    args = parser.parse_args()
    make(args.output, args.windows)
