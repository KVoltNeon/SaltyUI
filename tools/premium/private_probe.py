"""Atlas HWND pixel probe. Run only via python -B tools/isolated_windows.py python -B tools/premium/private_probe.py."""
import ctypes
import mmap
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import uuid

import win32gui
import win32process

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from isolated_windows import desktop


def build(folder, apps=("atlas",), *, reduce=False):
    for name in ("native", "src"):
        shutil.copytree(ROOT/name, folder/name)
    shutil.copy2(ROOT/"package.blood", folder)
    if reduce:
        host = folder/"native/window_win.cpp"
        query = "return SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, &enabled, 0) && !enabled;"
        source = host.read_text(encoding="utf8")
        if source.count(query) != 1:
            raise ValueError("Unknown system motion query")
        host.write_text(source.replace(query, "return 1;"), encoding="utf8")
    (folder/"examples").mkdir()
    for app in apps:
        source = (ROOT/f"tests/premium/{app}.blood.in" if app.endswith("_probe")
                  else ROOT/f"examples/{app}.blood")
        shutil.copy2(source, folder/f"examples/{app}.blood")
    render = folder/"native/render_win.cpp"
    source = render.read_text(encoding="utf8")
    probe = (HERE/"private_readback.cpp.in").read_text(encoding="utf8")
    for marker, extra in [("#include <dwrite.h>", "#include <d2d1_1.h>"),
                          ("struct EndTarget {", probe),
                          ("    EndScope scope(surf->target);", "    privateReadback(hwnd, surf->target);")]:
        if source.count(marker) != 1:
            raise ValueError(marker)
        source = source.replace(marker, extra+"\n"+marker)
    release = 'extern "C" void sui_render_release(uint64_t hwnd) {'
    if source.count(release) != 1:
        raise ValueError("Unknown release hook")
    source = source.replace(release, release+"\n    privateRelease(hwnd);")
    render.write_text(source, encoding="utf8")
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB", None)
    output = folder/"build/gui"
    output.mkdir(parents=True)
    for app in apps:
        subprocess.run(["blood", "build", f"salty.{app}.main", "--release", "-o", f"build/{app}.exe"],
                       cwd=folder, env=env, check=True)
        subprocess.run(["llvm-objcopy", "--subsystem=windows", f"build/{app}.exe", f"build/gui/{app}.exe"],
                       cwd=folder, env=env, check=True)
    return output


def trial(exe, mode):
    tag = "Local\\SaltyReadback-"+uuid.uuid4().hex
    env = dict(os.environ, SALTY_PRIVATE_MAP=tag, SALTY_D2D=mode, ATLAS_REDUCED="1")
    env.pop("SALTY_PRIVATE_MULTI", None)
    with mmap.mmap(-1, 64 + 1200 * 800 * 4, tagname=tag) as memory:
        proc = subprocess.Popen([exe], env=env, cwd=ROOT)
        hwnd = None
        previous = 0

        def read():
            nonlocal hwnd, previous
            end = time.monotonic() + 4
            while time.monotonic() < end and proc.poll() is None:
                sequence, stage, hr, w, h, fmt, handle = struct.unpack_from("<6IQ", memory)
                if not sequence or sequence & 1 or sequence <= previous:
                    time.sleep(.004)
                    continue
                pos = 64 + 4*(656*w+580)
                pixel = tuple(memory[pos:pos+3][::-1])
                if sequence != struct.unpack_from("<I", memory)[0]:
                    continue
                if win32process.GetWindowThreadProcessId(handle)[1] != proc.pid:
                    raise RuntimeError("Wrong client PID")
                hwnd = handle
                if hr or stage != 5 or (w, h, fmt) != (1200, 800, 87):
                    raise RuntimeError(f"Readback stage {stage}, HRESULT 0x{hr:08x}, {w}x{h}, format {fmt}")
                if ctypes.windll.user32.GetDpiForWindow(ctypes.c_void_p(hwnd)) != 96:
                    raise RuntimeError("Expected 96 DPI")
                previous = sequence
                return pixel
            raise TimeoutError(f"No new private frame, process status {proc.poll()}")

        try:
            pixels = [read()]
            for delta in (-120, 120):
                x, y = win32gui.ClientToScreen(hwnd, (580, 560))
                win32gui.PostMessage(hwnd, 0x20a, (delta & 65535) << 16, (x & 65535) | ((y & 65535) << 16))
                until = time.monotonic()+5
                while time.monotonic() < until:
                    sample = read()
                    if sample != pixels[-1]:
                        pixels.append(sample)
                        break
                else:
                    raise TimeoutError("No change at wheel marker")
            print(mode, "Atlas HWND marker at 580,656", pixels, flush=True)
            # Same per-channel tolerance as the desktop wheel marker. Hardware
            # and software can round the JPEG sample differently.
            expected = [(93, 38, 17), (247, 247, 242), pixels[0]]
            if any(abs(a-b) > 8 for rgb, ref in zip(pixels, expected) for a,b in zip(rgb, ref)):
                raise RuntimeError("Unexpected Atlas wheel pixels")
        finally:
            if proc.poll() is None and hwnd:
                win32gui.PostMessage(hwnd, 0x10, 0, 0)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if proc.returncode:
            raise RuntimeError(f"Unexpected exit code {proc.returncode}")


if __name__ == "__main__":
    if not desktop().startswith("SaltyTest-"):
        sys.exit("Private desktop required")
    parent = ROOT/"build/private-probe"
    parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        exe = build(Path(tmp))/"atlas.exe"
        for mode in ["software", "default"]:
            trial(exe, mode)
