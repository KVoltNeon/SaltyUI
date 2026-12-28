"""Assemble the local Windows review ZIP from verified captures and recorded data."""
import json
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


def render():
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
<main><h2 id="motion">Interaction recordings</h2>
<p>Six seconds each, captured at 30 fps from Windows clients at 96 DPI. Both modes receive
the same input sequence. Native timings were collected separately on the 60 Hz display.</p>"""
    for app in ("gallery", "atlas"):
        yield f"<h3>{app.title()}</h3><section>"
        yield media(app+"-normal.mp4", "Normal motion")
        yield media(app+"-reduced.mp4", "Reduced motion")
        yield "</section>"
    yield '<h2 id="compare">Before and after</h2><p>Open any image for the native resolution.</p>'
    for app in ("gallery", "atlas", "workspace", "editor"):
        yield f"<h3>{app.title()}</h3><section>"
        yield media(app+"-before.png", "0.2.0 · Tagged build")
        yield media(app+"-after.png", "0.3.0 · Local candidate")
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
    yield """</section><h2 id="results">Native paint intervals</h2>
<p>Intervals start at a paint that requested another frame. The two reduced-motion runs
settled with no active intervals. These timestamps exclude recording and do not measure scanout.</p>"""
    timing = json.loads((ROOT/"benchmarks/030/animation-package.json").read_text(encoding="utf8"))
    for trial in timing["trials"]:
        if not trial["reduced"]:
            stats = trial["paint_interval_ms"]
            yield (f'<p><b>{trial["name"].title()}</b> &nbsp; {stats["n"]} intervals · '
                   f'p50 {stats["p50"]} ms · p95 {stats["p95"]} ms · p99 {stats["p99"]} ms · '
                   f'{trial["stalls_50ms"]} stalls of 50 ms or more</p>')
    yield """<p>See the Markdown report in docs/candidate-0.3.md for the separate input measurements,
including variable wheel latency. The benchmarks folder contains the recorded samples.
Source links in the report refer to the matching local repository.</p></main></html>"""


def main():
    ART.clear()
    page = "\n".join(render())
    for name in ART:
        if (REVIEW/name).stat().st_size < 256:
            raise ValueError(name)
    index = REVIEW/"index.html"
    index.write_text(page, encoding="utf-8")
    with ZipFile(PACKAGE, "w", compression=ZIP_DEFLATED, compresslevel=5) as bundle:
        bundle.write(index, "index.html")
        for name in sorted(ART):
            bundle.write(REVIEW/name, name)
        for name in ("candidate-0.3.md", "pickers.md", "motion.md", "view.md", "validation.md"):
            bundle.write(ROOT/"docs"/name, "docs/"+name)
        for path in sorted((ROOT/"benchmarks/030").glob("*.json")):
            bundle.write(path, "benchmarks/030/"+path.name)
        bundle.write(ROOT/"benchmarks/animation-lifecycle.json", "benchmarks/animation-lifecycle.json")
        bundle.write(ROOT/"build/rc-0.3.0/SHA256SUMS", "SHA256SUMS")
    with ZipFile(PACKAGE) as bundle:
        if bundle.testzip() is not None:
            raise RuntimeError("Review ZIP verification failed")
    print(PACKAGE, len(ART), "captures")


if __name__ == "__main__":
    main()
