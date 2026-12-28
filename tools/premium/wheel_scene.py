"""Compare both reduced Atlas display lists without a native window or timer."""
import difflib
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from headless_wheel import FIXTURE, REF, ROOT


DESCRIBE = r"""
pub fn Scene.describe(s: Scene, mut rows: Vec<u8>) {
    for cmd in s.commands {
        match cmd {
            .Box { rect, color, radius, stroke } =>
                rows.push_bytes("box ${rect.x} ${rect.y} ${rect.w} ${rect.h} $color $radius $stroke\n"),
            .Line { x, y, x2, y2, color, stroke } =>
                rows.push_bytes("line $x $y $x2 $y2 $color $stroke\n"),
            .Text { rect, first, last, size, color, weight } =>
                rows.push_bytes("text ${rect.x} ${rect.y} ${rect.w} ${rect.h} $first $last $size $color $weight\n"),
            .Mark { rect, start, end, first, last, size, color, weight } =>
                rows.push_bytes("mark ${rect.x} ${rect.y} ${rect.w} ${rect.h} $start $end $first $last $size $color $weight\n"),
            .Premium { rect, kind, first, last, a, b, radius, width } =>
                rows.push_bytes("paint ${rect.x} ${rect.y} ${rect.w} ${rect.h} $kind $first $last $a $b $radius $width\n"),
            .Clip(r) => rows.push_bytes("clip ${r.x} ${r.y} ${r.w} ${r.h}\n"),
            .Unclip => rows.push_bytes("unclip\n")
        }
    }
    for b in s.bytes { rows.push_bytes("$b ") }
    rows.push_bytes("\n")
}
"""
EMIT = """
            let rows = Vec.new<u8>()
            f.scene.describe(mut rows)
            let text = std.text.from_utf8_slice(rows[..rows.len()]) ?? ""
            let written = try std.sys.Stdio.write_out(text)
            if text.len() == 0 || written.is_err() { return 1 }
        }
        0
    }
}
"""


def trace(source, folder, legacy):
    for name in ("src", "native"):
        shutil.copytree(source/name, folder/name)
    shutil.copy2(source/"package.blood", folder)
    with (folder/"src/render.blood").open("a", encoding="utf8") as out:
        out.write(DESCRIBE)
    code = (source/"examples/atlas.blood").read_text(encoding="utf8").split("pub fn main()")[0]
    case = FIXTURE.read_text(encoding="utf8").split("let stop =")[0].replace("4224u64", "2u64")
    if not legacy:
        case = case.replace("// SET_REDUCTION", "f.set_reduced_motion(true)")
    case = case.replace("// PAINT", "salty.draw(app,mut f,packet)" if legacy else
                        "salty.draw_at(app,mut f,packet,now+4000000)")
    (folder/"atlas.blood").write_text(code+case+EMIT, encoding="utf8")
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB", None)
    exe = folder/("scene.exe" if os.name == "nt" else "scene")
    subprocess.run(["blood", "build", "salty.atlas.main", "--release", "-o", exe.name],
                   cwd=folder, check=True, env=env)
    return subprocess.check_output([exe], cwd=folder, timeout=10).replace(b"\r\n", b"\n")


def main():
    old = REF/"salty-020"
    if (subprocess.check_output(["git","rev-parse","HEAD"], cwd=old, text=True).strip()
            != "0212979927d3555d57737a0125dfdc132e838ab9" or
            subprocess.check_output(["git","status","--porcelain","--","src","native",
                                     "package.blood","examples/atlas.blood"], cwd=old)):
        raise ValueError("Expected clean v0.2.0")
    with tempfile.TemporaryDirectory(dir=REF, prefix="wheel-scene-") as tmp:
        before = trace(old, Path(tmp)/"before", True)
        after = trace(ROOT, Path(tmp)/"after", False)
    if before != after:
        for line in difflib.unified_diff(before.decode().splitlines(), after.decode().splitlines(), n=0):
            print(line[:140])
        raise ValueError("Display list changed")
    if len(after.splitlines()) != 65+64+2:
        raise ValueError("Expected two scenes and their byte arrays")
    print("Equal down and up display lists, SHA-256", hashlib.sha256(after).hexdigest())


if __name__ == "__main__":
    main()
