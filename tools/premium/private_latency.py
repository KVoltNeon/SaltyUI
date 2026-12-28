"""Measure Atlas post through EndDraw on an isolated desktop. No pixel polling."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from animation import insert, stats
from compare import ROOT, REF, click, digest, machine, place, post, user, wheel, windows
from windows_smoke import wait_for
from isolated_windows import desktop

HOOK = r"""
#include <stdio.h>
static struct Stamp { unsigned kind; LARGE_INTEGER tick; } stamps[4096];
static unsigned used;
extern "C" void mark(unsigned kind) {
    if (used >= 4096) return;
    stamps[used].kind = kind;
    QueryPerformanceCounter(&stamps[used++].tick);
}
"""
FLUSH = r"""
    for (unsigned i = 0; i < used; ++i)
        printf("%u %lld\n", stamps[i].kind, stamps[i].tick.QuadPart);
    fflush(stdout);
"""


def instrument(source, stage):
    for name in ("native", "src"):
        shutil.copytree(source/name, stage/name)
    for path in ("package.blood", "examples/atlas.blood"):
        shutil.copy2(source/path, stage)
    win = stage/"native/window_win.cpp"
    code = insert(win.read_text(encoding="utf8"), '#include "window.h"', '#include "window.h"\n'+HOOK)
    stop = 'extern "C" void sui_stop() {'
    code = insert(code, stop, stop+FLUSH)
    for marker, kind in (("case WM_MOUSEMOVE:", 1), ("case WM_MOUSELEAVE:", 2),
                         ("case WM_MOUSEWHEEL: {", 3), ("case WM_PAINT: {", 4),
                         ("case WM_LBUTTONUP: case WM_RBUTTONUP: {", 5)):
        code = insert(code, marker, marker+f" mark({kind});")
    win.write_text(code, encoding="utf8")
    render = stage/"native/render_win.cpp"
    code = 'extern "C" void mark(unsigned);\n'+render.read_text(encoding="utf8")
    for marker, kind in (("s->target->BeginDraw();", 6), ("EndScope scope(surf->target);", 7),
                         ("if (surf->requestHardware)", 8)):
        code = insert(code, marker, f"mark({kind}); "+marker)
    render.write_text(code, encoding="utf8")
    env = dict(os.environ, BLOOD_CPU="x86-64")
    env.pop("BLOOD_DB", None)
    subprocess.run(["blood","build","salty.atlas.main","-o","atlas.exe"], cwd=stage, env=env, check=True)
    return stage/"atlas.exe"


def qpc():
    tick = c.c_longlong()
    if not c.windll.kernel32.QueryPerformanceCounter(c.byref(tick)):
        raise RuntimeError("QPC failed")
    return tick.value


def trial(name, exe, hz):
    env = dict(os.environ, ATLAS_REDUCED="1")
    env.pop("SALTY_D2D", None)
    posted = []
    with tempfile.TemporaryFile() as data:
        proc = subprocess.Popen([exe], cwd=ROOT, env=env, stdout=data)
        try:
            hwnd = wait_for(proc, lambda: windows(proc.pid).get("Atlas | SaltyUI"))
            pt = place(hwnd)
            wait_for(proc, lambda: user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"))
            for kind, x, y in [(5, 1102, 36), (3, 580, 560)]:
                post(hwnd, 0x200, 0, x | y << 16)
                time.sleep(.15)
                for i in range(12):
                    time.sleep(.061+i%7*.001)
                    posted.append((kind,qpc()))
                    if kind == 5:
                        click(hwnd,x,y)
                    else:
                        wheel(hwnd,pt,120 if i%2 else -120)
            time.sleep(.15)
            if not user.GetPropW(hwnd, "SaltyUI.Render.Upgraded"):
                raise RuntimeError("Lost hardware target")
            post(hwnd,0x10)
            if proc.wait(4):
                raise RuntimeError("Atlas failed")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        data.seek(0)
        events = [tuple(map(int,line.split())) for line in data]
    if not 0 < len(events) < 4096:
        raise RuntimeError("Invalid native event trace")
    row = dict(app=name, click=[], wheel=[])
    for i,(kind,t) in enumerate(posted):
        end = posted[i+1][1] if i+1 < len(posted) else qpc()
        sample = [(k,round((tick-t)*1e6/hz,1)) for k,tick in events if t <= tick < end]
        kinds = [k for k,v in sample]
        if kinds.count(kind) != 1 or 8 not in kinds[kinds.index(kind)+1:]:
            raise RuntimeError(f"Missing input or render after post {i}: {kinds}")
        row["wheel" if kind == 3 else "click"].append(sample)
    return row


def summarize(trials, app, key):
    samples = [s for t in trials if t["app"] == app for s in t[key]]
    values = {field:[] for field in ("delivery","paint","scene","draw","end_draw","total")}
    extra = 0
    for sample in samples:
        kinds = [k for k,v in sample]
        extra += kinds.count(8)-1
        pos = -1
        previous = 0
        for field, kind in zip(values, (3 if key=="wheel" else 5,4,6,7,8)):
            pos = kinds.index(kind, pos+1)
            at = sample[pos][1]
            values[field].append((at-previous)/1000)
            previous = at
        values["total"].append(previous/1000)
    return dict(ms={field:stats(v) for field,v in values.items()}, additional_paints=extra,
                stalls_50ms=sum(v>=50 for v in values["total"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=5, help="Launch pairs in each of the two series")
    parser.add_argument("--output", type=Path, default=ROOT/"build/private-latency.json")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("Expected at least one launch pair")
    if not desktop().startswith("SaltyTest-"):
        raise SystemExit("Run via tools/isolated_windows.py")
    old = REF/"salty-020"
    version = subprocess.check_output(["git","rev-parse","HEAD"], cwd=old, text=True).strip()
    if version != "0212979927d3555d57737a0125dfdc132e838ab9" or subprocess.check_output(
            ["git","status","--porcelain","--","native","src","package.blood","examples/atlas.blood"], cwd=old):
        raise RuntimeError("Expected clean 0.2.0")
    freq = c.c_longlong()
    if not c.windll.kernel32.QueryPerformanceFrequency(c.byref(freq)):
        raise RuntimeError("QPC unavailable")
    report = dict(machine=machine(), dpi=96, baseline=version, qpc_hz=freq.value, pairs=[],
                  clock="QPC microseconds from first PostMessage, isolated desktop, no readback",
                  marks=["unused","move","leave","wheel","paint","up","begin","end","returned"])
    with tempfile.TemporaryDirectory(dir=REF,prefix="atlas-timing-") as folder:
        apps = {k:instrument(p,Path(folder)/k) for k,p in (("baseline",old),("candidate",ROOT))}
        report["exe_sha256"] = {k:digest(v) for k,v in apps.items()}
        for series in range(2):
            rows = []
            for i in range(args.rounds):
                for name in (reversed(apps) if (series+i)%2 else apps):
                    rows.append(trial(name,apps[name],freq.value))
            summary = {app:{k:summarize(rows,app,k) for k in ("click","wheel")} for app in apps}
            for app in apps:
                print(series+1,app,*[summary[app][k]["ms"]["total"] for k in ("click","wheel")],flush=True)
            report["pairs"].append(dict(trials=rows,summary=summary))
            args.output.write_text(json.dumps(report)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
