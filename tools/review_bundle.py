"""Assemble the local Windows review ZIP from verified captures and recorded data."""
import argparse
import json
import subprocess
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT/"build/review"
PACKAGE = ROOT/"build/SaltyUI-0.3.0-review.zip"
ART = set()


def media(name, label):
    ART.add(name)
    if name.endswith(".mp4"):
        tag = f'<video controls muted playsinline preload="metadata" src="{name}"></video>'
    else:
        tag = f'<a href="{name}"><img loading="lazy" src="{name}" alt="{label}"></a>'
    return f'<figure>{tag}<figcaption>{label}</figcaption></figure>'


def render(release=False):
    yield """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SaltyUI 0.3.0 · Windows review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f6fb;color:#172941;font:16px/1.5 system-ui}
header{background:linear-gradient(100deg,#10234c,#214bab 72%,#197679);color:white}
header>div,main{max-width:1500px;margin:auto;padding:26px 4vw}
nav{display:flex;gap:16px;flex-wrap:wrap}nav a{color:white;text-underline-offset:4px}
h1{font-size:clamp(32px,4vw,62px);margin:4px 0 12px;line-height:1.15}
h2{margin:22px 0 8px}h3{margin:18px 0 8px}p{max-width:78ch}
section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
figure{background:white;margin:0;overflow:hidden;border-radius:12px;box-shadow:0 2px 10px #19326114}
img,video{max-width:100%;height:auto;display:block;margin:auto}
figcaption{padding:12px 16px;font-size:14px;color:#354f73}
@media(max-width:760px){section{grid-template-columns:1fr}}
</style>
<header><div>SaltyUI &nbsp; / &nbsp; Windows x64 &nbsp; / &nbsp; Local candidate
<h1>Responsive controls and motion</h1>
<nav><a href="#motion">Recordings</a><a href="#compare">Before and after</a>
<a href="#screens">Layout tests</a><a href="#starter">Independent starter</a>
<a href="#results">Measurements</a></nav></div></header>
<main><h2 id="motion">Interaction recordings</h2>"""
    if release:
        yield """<p>Windows Direct2D and DirectWrite at 96 DPI, rendered offscreen at 1280 × 800.
Each sequence shows the same input over 195 scripted frames at 60 fps.
The native timing measurements below come from a separate live window test.</p>"""
    else:
        yield """<p>Six seconds each, captured at 30 fps from Windows clients at 96 DPI. Both modes receive
the same input sequence. Native timings were collected separately on the 60 Hz display.</p>"""
    base = "docs/screens/030/" if release else ""
    capture = base+"release/" if release else ""
    for app in ("gallery", "atlas"):
        yield f"<h3>{app.title()}</h3><section>"
        yield media(capture+app+"-normal.mp4", "Normal motion")
        yield media(capture+app+"-reduced.mp4", "Reduced motion")
        yield "</section>"
    yield '<h2 id="compare">Before and after</h2><p>Open any image for the native resolution.</p>'
    for app in ("gallery", "atlas", "workspace", "editor"):
        yield f"<h3>{app.title()}</h3><section>"
        yield media(base+app+"-before.png", "0.2.0 · Tagged build")
        if release and app in ("atlas", "gallery"):
            yield media(capture+app+"-1280-light.png", "0.3.0 · Release candidate, offscreen")
        elif release:
            yield media(base+app+".png", "0.3.0 · Earlier native capture")
        else:
            yield media(app+"-after.png", "0.3.0 · Local candidate")
    if release:
        yield '<h2 id="screens">Layout and interaction states</h2>'
        for width in (360, 768, 1280):
            yield f"<h3>{width} DIPs</h3><section>"
            for pose, label in (("light", "Light focus"), ("dark", "Dark focus"),
                                ("picker", "Open picker"), ("empty", "Empty search"),
                                ("motion", "In motion"), ("reduced", "Reduced endpoint")):
                for app in ("gallery", "atlas"):
                    yield media(f"{capture}{app}-{width}-{pose}.png", app.title()+" · "+label)
            yield "</section>"
        yield '<h3>Other demos · Earlier native captures</h3><section>'
        for app in ("hello", "data", "motion", "prism"):
            yield media(base+app+".png", "Lights" if app == "hello" else app.title())
        yield '</section><h2 id="starter">Independent starter · Earlier native captures</h2><section>'
        yield media(base+"starter-search.png", "Filtered picker")
        yield media(base+"starter-narrow.png", "Wrapped toolbar")
        yield from results("animation-turn", "release-candidate-0.3.0")
        return
        yield "</section>"
    yield '<h2 id="screens">Layout and interaction states</h2><section>'
    for name, label in (("gallery-motion", "Easing and spring comparison"),
                        ("gallery-list", "10,000 virtualized samples"),
                        ("atlas-picker", "Search by title or location"),
                        ("atlas-preview", "Photo preview"),
                        ("data-after", "Data · One million generated records"),
                        ("hello-after", "Lights · Desktop switch"),
                        ("prism-after", "Prism · Vector paths and gradients"),
                        ("motion-after", "Motion · Spring sequence")):
        yield media(name+".png", label)
    yield "</section>"
    for width in (360, 768, 1280):
        yield f"<h3>{width} DIPs</h3><section>"
        for app in ("gallery", "atlas"):
            yield media(f"{app}-{width}.png", app.title()+" · Light")
            yield media(f"{app}-{width}-dark.png", app.title()+" · Dark")
        yield media(f"editor-{width}.png", "Editor · Measured toolbar")
        yield media(f"workspace-{width}.png", "Workspace · Navigation and chart")
        yield media(f"gallery-{width}-empty.png", "Search · Empty state")
        if width == 360:
            yield media("gallery-360-lower.png", "Gallery · Scroll to spring controls")
        yield "</section>"
    yield '<h2 id="starter">Independent starter</h2><section>'
    for state, label in (("initial", "Initial appearance"), ("search", "Filtered picker"),
                         ("selected", "Committed photo"), ("narrow", "Wrapped toolbar")):
        yield media("starter-"+state+".png", label)
    yield from results("animation-package", "candidate-0.3")


def results(name, report):
    yield """</section><h2 id="results">Native paint intervals</h2>
<p>Intervals start at a paint that requested another frame. The two reduced-motion runs
settled with no active intervals. These timestamps exclude recording and do not measure scanout.</p>"""
    timing = json.loads((ROOT/f"benchmarks/030/{name}.json").read_text(encoding="utf8"))
    for trial in timing["trials"]:
        if not trial["reduced"]:
            stats = trial["paint_interval_ms"]
            yield (f'<p><b>{trial["name"].title()}</b> &nbsp; {stats["n"]} intervals · '
                   f'p50 {stats["p50"]} ms · p95 {stats["p95"]} ms · p99 {stats["p99"]} ms · '
                   f'{trial["stalls_50ms"]} stalls of 50 ms or more</p>')
    yield f"""<p>See the Markdown report in <a href="docs/{report}.md">docs/{report}.md</a> for the separate input measurements,
including variable wheel latency. The benchmarks folder contains the recorded samples.
Source links in the report refer to the matching local repository.</p></main></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="Bundle the release validation captures")
    release = parser.parse_args().release
    source = ROOT if release else REVIEW
    package = PACKAGE.with_stem(PACKAGE.stem+"-final") if release else PACKAGE
    candidate = "rc-0.3.0-final" if release else "rc-0.3.0"
    ART.clear()
    page = "\n".join(render(release))
    def capture(name):
        path = source / name
        if release and not path.exists():
            pin = "44a17bd4a5e10aa1254263fa40157a950a14751d"
            return subprocess.check_output(["git", "show", f"{pin}:{name}"], cwd=ROOT)
        return path.read_bytes()
    if not release:
        (REVIEW/"index.html").write_text(page, encoding="utf-8")
    with ZipFile(package, "w", compression=ZIP_DEFLATED, compresslevel=5) as bundle:
        bundle.writestr("index.html", page)
        for name in sorted(ART):
            data = capture(name)
            if len(data) < 256:
                raise ValueError(name)
            bundle.writestr(name, data)
        if release:
            for name in ("release-candidate-0.3.0", "wheel-latency", "appearance-0.3", "refinement-0.3",
                         "notes-0.3.0", "release-0.3.0"):
                bundle.write(ROOT/f"docs/{name}.md", f"docs/{name}.md")
        for name in ("candidate-0.3.md", "pickers.md", "motion.md", "view.md", "validation.md"):
            bundle.write(ROOT/"docs"/name, "docs/"+name)
        for path in sorted((ROOT/"benchmarks/030").glob("*.json")):
            bundle.write(path, "benchmarks/030/"+path.name)
        bundle.write(ROOT/"benchmarks/animation-lifecycle.json", "benchmarks/animation-lifecycle.json")
        bundle.write(ROOT/"build"/candidate/"SHA256SUMS", "SHA256SUMS")
    with ZipFile(package) as bundle:
        if bundle.testzip() is not None:
            raise RuntimeError("Review ZIP verification failed")
    print(package, len(ART), "captures")


if __name__ == "__main__":
    main()
