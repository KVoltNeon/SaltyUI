"""Exercise a trusted Windows demo ZIP on a visible 1280x900 or larger 96 DPI desktop."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import package
import windows_smoke as smoke
import prism
from windows_smoke import click, visible_pixel as pixel, post, wait_for, windows


def atlas(proc, hwnd):
    # Distinct warm and cool markers in the hero and both rows of photos.
    markers = [(850, 194, 0, 2, 45), (231, 584, 2, 0, 12), (580, 656, 0, 2, 25),
               (897, 580, 2, 0, 10), (90, 792, 1, 0, 2), (490, 792, 0, 2, 35),
               (1020, 792, 2, 1, 3)]

    def loaded():
        for x, y, high, low, gap in markers:
            rgb = pixel(hwnd, x, y).to_bytes(4, "little")
            if rgb[high] <= rgb[low] + gap:
                return False
        return True

    wait_for(proc, loaded)
    click(hwnd, 1000, 36)
    wait_for(proc, lambda: pixel(hwnd, 966, 36) == 0x6AF8D6)


def motion(proc, hwnd):
    # The 504px timeline advances 56px/s. Seek to the midpoint while paused.
    def filled(x):
        return pixel(hwnd, x, 442) == 0xE34B59

    if smoke.reduced_motion():
        # The host asks for three stationary phases, each 168 pixels apart.
        def phase(i):
            x = 128 + i*168
            wait_for(proc, lambda: filled(x) and not filled(x+25))
        phase(0)
        click(hwnd, 43, 442)
        phase(1)
        time.sleep(.45)
        phase(1)
        click(hwnd, 550, 442)
        phase(2)
        click(hwnd, 89, 442)
        phase(0)
        print("Motion system reduction, step, seek and reset passed")
        return

    wait_for(proc, lambda: filled(152))
    click(hwnd, 43, 442)
    click(hwnd, 380, 442)
    wait_for(proc, lambda: filled(380) and not filled(396))
    time.sleep(.45)
    if not filled(380) or filled(396):
        raise RuntimeError("Motion did not hold the paused seek position")
    click(hwnd, 43, 442)
    wait_for(proc, lambda: filled(410))
    click(hwnd, 89, 442)
    wait_for(proc, lambda: filled(130) and not filled(180))


def wait_canvas(proc, hwnd, x, y, color, name):
    try:
        wait_for(proc, lambda: pixel(hwnd, x, y) == color)
    except TimeoutError as err:
        raise RuntimeError(
            f"{name} at {smoke.rect(hwnd)} expected {color:#x} at ({x}, {y}), saw {pixel(hwnd, x, y):#x}"
        ) from err


def console(proc, hwnd):
    # Start in light mode (0xeff4f2ff), then click the dark-mode switch at (316, 30) (width 896).
    wait_canvas(proc, hwnd, 8, 8, 0xf2f4ef, "Archive log")
    width, _ = smoke.rect(hwnd)
    if width != 896:
        raise RuntimeError(f"Archive log expected width 896, got {smoke.rect(hwnd)}")
    click(hwnd, 316, 30)
    wait_canvas(proc, hwnd, 8, 8, 0x201c07, "Archive log")


def library(proc, hwnd):
    # Start in dark mode (0x131516ff), then click the rightmost 38x38 masthead theme button.
    wait_canvas(proc, hwnd, 8, 8, 0x161513, "Vesper")
    w, h = smoke.rect(hwnd)
    narrow = w < 760
    margin = 16.0 if narrow else min(78.0, w * 0.055)
    pad = 0.0 if narrow else (4.0 if (w < 900 or h < 720) else 14.0)
    click(hwnd, round(w - margin - pad - 19.0), round(margin * 0.5 + pad + 19.0))
    wait_canvas(proc, hwnd, 8, 8, 0xeef4f7, "Vesper")


def sona(proc, hwnd):
    wait_canvas(proc, hwnd, 8, 8, 0x100d0d, "Sona sidebar")
    width, _ = smoke.rect(hwnd)
    x = width - 300
    wait_for(proc, lambda: pixel(hwnd, x, 10) != 0x1e1919)
    smoke.send_key(hwnd, ord("Q"))
    wait_canvas(proc, hwnd, x, 10, 0x1e1919, "Sona queue")
    smoke.send_key(hwnd, ord("Q"))
    wait_for(proc, lambda: pixel(hwnd, x, 10) != 0x1e1919)


def preferences(proc, hwnd):
    wait_canvas(proc, hwnd, 8, 8, 0xe1edf3, "Reading preferences")
    smoke.send_key(hwnd, 9)  # Tab to Dark mode.
    smoke.send_key(hwnd, 32)
    wait_canvas(proc, hwnd, 8, 8, 0x111315, "Reading preferences")
    smoke.send_key(hwnd, 32)
    wait_canvas(proc, hwnd, 8, 8, 0xe1edf3, "Reading preferences")


DEMOS = {
    "atlas": ("Atlas | SaltyUI", atlas),
    "motion": ("Motion | SaltyUI", motion),
    "prism": ("Prism | SaltyUI", prism.check),
    "hello": ("SaltyUI Lights", smoke.hello),
    "editor": ("SaltyUI Editor", smoke.editor),
    "data": ("SaltyUI Data", smoke.data),
    "workspace": ("SaltyUI Workspace", smoke.workspace),
    "gallery": ("SaltyUI Gallery", smoke.gallery),
    "console": ("Archive log", console),
    "library": ("Vesper | Music Library", library),
    "sona": ("Sona", sona),
    "preferences": ("Reading preferences", preferences),
}


def check(archive, folder, *, isolated=False):
    assets = {f"assets/atlas/{i}.jpg" for i in range(7)}
    assets.update(f"assets/sona/{i}.png" for i in range(16))
    assets.update(f"assets/sona/{file}" for file in (
        "hero.png", "vinyl.png", "InterVariable.ttf", "Inter-LICENSE.txt", "Rune-LICENSE.txt", "README.md"))
    copies = {name: name for name in assets | {"LICENSE"}}
    copies.update({"RUNE-LICENSE": "inventory/rune/LICENSE", "Read me.txt": "tools/release/demos.txt",
                   "GPUI-LICENSE": "inventory/gpui/notices/LICENSE-APACHE",
                   "BLOOD-LICENSE": "tools/toolchain/BLOOD-LICENSE"})
    notices = {"NOTICE.md": ("SaltyUI", "Rune", "GPUI", "BLOOD"),
               "BLOOD-THIRD-PARTY-NOTICES.md": ("Copyright", "Apache", "MIT"),
               "BLOOD-UNICODE-LICENSE.txt": ("Unicode", "Copyright")}
    expected = set(copies) | set(notices) | {name + ".exe" for name in DEMOS}
    with zipfile.ZipFile(archive) as bundle:
        files = package.local_files(smoke.ROOT)
        app = package.app_files(package.release_version(files), package.runtime(files))
        sources = package.framework_files()
        required = {"README.md": package.source_bytes(smoke.ROOT / "tools/release/download.md")}
        required.update({f"App/{path}": data for path, data in app.items()})
        required.update({f"Framework/{path}": data for path, data in sources.items()})
        programs = {"Windows/" + path for path in expected}
        if sorted(bundle.namelist()) != sorted(programs | required.keys()):
            raise ValueError("Unexpected distribution layout, missing files or duplicates")
        for name, data in required.items():
            if bundle.read(name) != data:
                raise ValueError(f"Release copy differs from source: {name}")
        if any(not bundle.getinfo(path).file_size for path in programs):
            raise ValueError("Empty demo, artwork or notice")
        for name, path in copies.items():
            expected_bytes = (smoke.ROOT / path).read_bytes()
            if name not in assets:
                expected_bytes = expected_bytes.replace(b"\r\n", b"\n")
            if bundle.read("Windows/" + name) != expected_bytes:
                raise ValueError(f"Archive copy differs from this checkout: {name}")
        for name, terms in notices.items():
            text = bundle.read("Windows/" + name).decode("utf-8")
            if not all(term in text for term in terms):
                raise ValueError(f"Incomplete notice: {name}")
        bundle.extractall(folder, members=programs)
        print(f"PASS {len(sources)} source files, {len(app)} app files and {len(programs)} Windows files")
    folder = folder / "Windows"

    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE",
                                            "LOCALAPPDATA", "APPDATA") if key in os.environ}
    env["PATH"] = str(Path(env["SYSTEMROOT"]) / "System32")
    for name, (title, test) in DEMOS.items():
        proc = subprocess.Popen([folder / (name + ".exe")], cwd=folder, env=env)
        try:
            hwnd = wait_for(proc, lambda: windows(proc.pid).get(title))
            if smoke.user.GetDpiForWindow(hwnd) != 96:
                raise RuntimeError("Set the test display to 100% scaling")
            if isolated:
                # An inactive Win32 desktop has no composited desktop image.
                # Check for a live target and exercise the shipped binaries
                # without changing their renderer or claiming a pixel pass.
                import ctypes as c
                from ctypes import wintypes as w
                prop = smoke.user.GetPropW
                prop.argtypes = [w.HWND, w.LPCWSTR]
                prop.restype = c.c_void_p
                wait_for(proc, lambda: prop(hwnd, "SaltyUI.Render.Direct2D.v1"))
                if name == "workspace":
                    wait_for(proc, lambda: "SaltyUI Inspector" in windows(proc.pid))
                if name == "atlas":
                    wait_for(proc, lambda: prop(hwnd, "SaltyUI.Render.Upgraded"))
            else:
                smoke.place_client(proc, hwnd)
                test(proc, hwnd)
            for window in windows(proc.pid).values():
                post(window, 0x10)
            if proc.wait(8):
                raise RuntimeError(f"{name} exited with {proc.returncode}")
            print("PASS launch, target and close" if isolated else "PASS", name, flush=True)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    if isolated:
        for script, exe in (("accessibility", "hello"), ("picker", "gallery")):
            subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                            smoke.ROOT/f"tests/services/{script}.ps1", "-Executable", folder/f"{exe}.exe"],
                           cwd=folder, check=True, timeout=30)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--isolated", action="store_true",
                        help="Private desktop launch, render target, shutdown and MSAA checks without pixels")
    args = parser.parse_args()
    if args.isolated:
        from isolated_windows import desktop
        if not desktop().startswith("SaltyTest-"):
            parser.error("--isolated requires tools/isolated_windows.py")
    if not __debug__:
        parser.error("windows_smoke requires enabled assertions")
    with tempfile.TemporaryDirectory(prefix="SaltyUI demos ") as temp:
        check(args.archive, Path(temp), isolated=args.isolated)
