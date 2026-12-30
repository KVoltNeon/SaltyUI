"""Check source pins and evidence, regenerate the Markdown index, or search the raw matrix."""
import argparse
import csv
from collections import Counter
import json
import lzma
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from archived import inventory_tables

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "inventory"
STATUS = ("missing", "partial", "implemented", "verified")
PINS = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf8"))


def cell(s):
    return s.replace("|", r"\|").replace("\n", " ")


def link(text):
    path, _, desc = text.partition(" ")
    path = path.rstrip(",")
    if not (ROOT / path).is_file():
        raise ValueError(f"Missing evidence {path}")
    return f"[{path}](../{path}) {cell(desc)}".rstrip()


def run(args, tables):
    totals = Counter()
    detail, evidence = [], []
    matches = 0
    for project in ("rune", "gpui"):
        counts = Counter()
        seen = set()
        expected = {}
        with (ROOT / "tools" / "inventory" / (project + "_evidence.tsv")).open(encoding="utf8") as f:
            for row in list(csv.reader(f, delimiter="\t"))[1:]:
                if row[0] in expected:
                    raise ValueError("Duplicate evidence " + row[0])
                expected[row[0]] = row[1:]
        for table in sorted(tables[project].glob("*.tsv.xz")):
            group = Counter()
            with lzma.open(table, "rt", encoding="utf8", newline="") as source:
                rows = csv.reader(source, delimiter="\t")
                if next(rows)[:8] != "id kind name source status replacement tests gaps".split():
                    raise ValueError(str(table))
                for row in rows:
                    ident, kind, name, url, status, replacement, tests, gap = row[:8]
                    owner = "rune" if project == "rune" else ident.partition("/")[0]
                    pin = PINS[owner]
                    prefix = f"https://github.com/{pin['repo']}/blob/{pin['rev']}/"
                    if not url.startswith(prefix) or not re.search(r"#L[1-9]\d*$", url):
                        raise ValueError(f"Unpinned source {url}")
                    if ident in seen or status not in STATUS:
                        raise ValueError(f"Duplicate ID or unknown status {ident}")
                    seen.add(ident)
                    group[status] += 1
                    if status != "missing":
                        if row[4:8] != expected.pop(ident, None):
                            raise ValueError(f"Regenerate {ident} from evidence")
                        title = f"{owner} {kind} {name}"
                        evidence.append(f"| [{cell(title)}]({url}) | {status} | {link(replacement)} | {link(tests)} | {cell(gap)} |")
                    if args.find and matches < args.limit and args.find.casefold() in " ".join(row).casefold():
                        print("\t".join(row[:8]))
                        matches += 1
            counts.update(group)
            path = f"{project}/{table.name}"
            url = f"https://github.com/KVoltNeon/SaltyUI/blob/v0.4.0/inventory/{path}"
            detail.append(f"| [{path[:-3]}]({url}) | {group.total():,} | " + " | ".join(f"{group[s]:,}" for s in STATUS) + " |")
        if expected:
            raise ValueError(f"Unmapped evidence {expected.keys()}")
        totals.update(counts)
    if args.find:
        return
    heading = """# Source coverage

These tables are a review queue. A package, its declarations and tests overlap. Row counts are not counts of distinct capabilities. A successful local test does not establish equivalent upstream behavior.

See [Rune](rune/README.md) and [GPUI with Zed companions](gpui/README.md) for provenance, limitations, notices and regeneration. Each TSV entry names its source revision and line, status, replacement, test and gap. Missing includes items awaiting manual review. Partial has an identified subset. Implemented requires the full mapped contract. Verified requires a reproducible equivalence check on the relevant platforms.

The report reads generated tables from the local v0.4.0 Git history. In a shallow clone run `git fetch origin tag v0.4.0` first. Locally regenerated tables take precedence per project. Python 3.11 or newer reads the XZ files without parser packages. For example, run \x60python tools/inventory/report.py --find uniform_list --limit 10\x60. Check the derived report with \x60python tools/inventory/report.py --check\x60. Change the evidence TSV first, regenerate its project, then run the report without arguments. Proposed improvements belong on [the board](../BOARD.md).

## Source index

| Table | Rows | Missing | Partial | Implemented | Verified |
| --- | ---: | ---: | ---: | ---: | ---: |
"""
    summary = f"| Total | {totals.total():,} | " + " | ".join(f"{totals[s]:,}" for s in STATUS) + " |"
    body = heading + "\n".join(detail + [summary]) + """

## Mapped contracts

| Upstream location | Status | BLOOD or platform binding | Evidence | Remaining gap |
| --- | --- | --- | --- | --- |
""" + "\n".join(evidence) + "\n"
    output = BASE / "README.md"
    if args.check:
        if output.read_text(encoding="utf8") != body:
            raise SystemExit("Stale inventory/README.md")
    else:
        output.write_text(body, encoding="utf8", newline="\n")
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--find")
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with inventory_tables("rune") as rune, inventory_tables("gpui") as gpui:
        run(args, {"rune": rune, "gpui": gpui})
