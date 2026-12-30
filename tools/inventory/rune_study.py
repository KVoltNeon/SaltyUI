"""Check the 0.5.0 capability matrix against the separate Rune study pin."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
MATRIX = ROOT / "docs/engineering/rune-parity.md"
PIN = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf8"))["rune_study"]
REPO = f"https://github.com/{PIN['repo']}"
BASE = f"{REPO}/tree/{PIN['rev']}"
ORIGINS = {
    "[R]": "", "[C]": "crates/", "[X]": "examples/",
    "[K]": "crates/rune-kit-core/src/", "[H]": "crates/rune-headless/src/",
    "[E]": "crates/rune-el/src/", "[A]": "crates/rune-host/src/",
}
# Split the dense modules in the two published API indexes. A parent reference
# cannot silently cover its children. Keep the outer .rs file as its own key.
SPLIT = set("""
[K] [H] [E] [A] [K]/controls [K]/containers [K]/overlays [K]/shell [K]/tokens
[K]/controls/text_input [K]/overlays/menu [E]/el [E]/el/handlers [E]/el/layout
[E]/el/scroll [E]/el/text [E]/el/tx [E]/el/visuals [E]/runtime [E]/runtime/cx
[A]/app [A]/window
""".split())


def matrix(text):
    lines = text.splitlines()
    for key, path in ORIGINS.items():
        definition = f"{key}: {BASE}/{path}".rstrip("/")
        if definition not in lines:
            raise ValueError(f"Missing or stale study link {key}")
    rows = {}
    for number, line in enumerate(lines, 1):
        if not line.startswith("|") or line.startswith(("| Capability |", "| ---")):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 6 or not all(cells):
            raise ValueError(f"Expected six fields at line {number}")
        name, sources, state, local, evidence, gap = cells
        if name in rows or state not in ("missing", "partial") or gap == "-":
            raise ValueError(f"Duplicate capability, unsupported status or missing gap at line {number}")
        for field in (local, evidence):
            if state == "missing" and field == "-":
                continue
            paths = re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", field)
            if not paths:
                raise ValueError(f"Expected local evidence for {name}")
            for path in paths:
                resolved = (MATRIX.parent / path).resolve()
                if Path(path).is_absolute() or not resolved.is_relative_to(ROOT) or not resolved.is_file():
                    raise ValueError(f"Missing local evidence for {name}: {path}")
        rows[name] = (sources.split(), state, line)
    if not rows:
        raise ValueError("Empty capability matrix")
    return rows


def family(path):
    for alias, root in ORIGINS.items():
        if alias in SPLIT and path.startswith(root):
            key = alias
            for part in path[len(root):].removesuffix(".rs").split("/"):
                if key not in SPLIT:
                    break
                key += "/" + part
            return key
    raise ValueError(f"Unrecognized index path {path}")


def scope(files, indexes):
    required = set()
    for path in files:
        if path.endswith("/Cargo.toml"):
            alias = {"crates": "[C]", "examples": "[X]"}.get(path.split("/")[0], "[R]")
            required.add(alias + "/" + path[len(ORIGINS[alias]):].removesuffix("/Cargo.toml"))
    packages = len(required)
    entries = Counter()
    for index, text in indexes.items():
        for number, line in enumerate(text.splitlines(), 1):
            if line.startswith("- "):
                match = re.search(r"\[(crates/[^\]:]+)(?::\d+)?\]$", line)
                if not match or match[1] not in files:
                    raise ValueError(f"Unknown source in {index} at line {number}")
                required.add(family(match[1]))
                entries[index] += 1
        if not entries[index]:
            raise ValueError(f"Empty API index {index}")
    return required, packages, entries


def check(rows, files, required):
    refs = {ref for sources, _, _ in rows.values() for ref in sources}
    unresolved = required - refs
    if unresolved:
        raise ValueError("Unmapped sources: " + " ".join(sorted(unresolved)))
    folders = {p[:i] for p in files for i, c in enumerate(p) if c == "/"}
    paths = {}
    for ref in sorted(refs):
        key, _, tail = ref.partition("/")
        if key not in ORIGINS or not tail:
            raise ValueError(f"Unknown reference {ref}")
        path = ORIGINS[key] + tail
        if path + ".rs" in files:
            path += ".rs"
        if path not in files and path not in folders:
            raise ValueError(f"Missing pinned source {ref}")
        kind = "blob" if path in files else "tree"
        paths[ref] = f"{REPO}/{kind}/{PIN['rev']}/{path}"
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rune", type=Path, default=ROOT.parent / "SaltyUI-references/rune-study")
    parser.add_argument("--find", help="Show matching rows and resolved upstream URLs")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    def git(*command):
        return subprocess.check_output(["git", "-C", args.rune, *command]).decode("utf8")

    rev = PIN["rev"]
    files = set(git("ls-tree", "-r", "--name-only", "-z", rev).rstrip("\0").split("\0"))
    indexes = {p: git("show", f"{rev}:{p}") for p in ("docs/api-index.md", "docs/kit-api-index.md")}
    rows = matrix(MATRIX.read_text(encoding="utf8"))
    required, packages, entries = scope(files, indexes)
    paths = check(rows, files, required)
    print(f"Rune {rev}: {packages} packages, {len(required) - packages} indexed source families")
    for index, count in entries.items():
        print(f"{index}: {count} entries")
    states = Counter(state for _, state, _ in rows.values())
    print(f"{len(rows)} capabilities: {states['partial']} partial, {states['missing']} missing")
    if args.find:
        matches = [(refs, line) for refs, _, line in rows.values() if args.find.casefold() in line.casefold()]
        for refs, line in matches[:max(0, args.limit)]:
            print(line)
            for ref in refs:
                print(f"  {paths[ref]}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError) as problem:
        raise SystemExit(str(problem)) from None
