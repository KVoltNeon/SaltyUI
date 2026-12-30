"""Index pinned GPUI and the Zed UI companions. No Rust toolchain needed."""
import argparse
from contextlib import nullcontext
import csv
import io
import lzma
import re
import subprocess
import tomllib
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from archived import inventory_tables

from tree_sitter import Language, Parser
import tree_sitter_rust


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "inventory" / "gpui"
REVISIONS = {
    "zed": "653d9b9fb1201edc55902db5996e190e260f720c",
    "gpui": "ae352876787d0f3ec39592b7ba8fc6186eb4700e",
}
COMPANIONS = """component component_preview gpui_tokio input_latency_ui inspector_ui
markdown menu miniprofiler_ui picker picker_preview platform_title_bar syntax_theme
theme theme_settings ui ui_input ui_macros ui_prompt workspace""".split()
FIELDS = "id kind name source status replacement tests gaps visibility".split()
RUST = Parser(Language(tree_sitter_rust.language()))
ITEMS = {
    "struct_item": "struct", "type_item": "type", "associated_type": "type",
    "enum_item": "enum", "enum_variant": "variant", "field_declaration": "field",
    "mod_item": "module", "const_item": "constant", "static_item": "static",
    "function_item": "function", "function_signature_item": "signature",
    "trait_item": "trait", "macro_definition": "macro", "union_item": "union",
    "impl_item": "impl", "use_declaration": "reexport", "macro_invocation": "invocation",
}


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def item_text(node):
    return " ".join(node.text.decode().split()) if node else ""


def uses(node, prefix=""):
    if node.type == "scoped_use_list":
        path = prefix + item_text(node.child_by_field_name("path")) + "::"
        yield from uses(node.child_by_field_name("list"), path)
    elif node.type == "use_list":
        for child in node.named_children:
            if not child.type.endswith("_comment"):
                yield from uses(child, prefix)
    else:
        yield node.start_point.row + 1, prefix + item_text(node)


def declarations(node, scope="", inherited=""):
    attrs = ""
    for child in node.named_children:
        tag = child.type
        if tag == "attribute_item":
            attrs += item_text(child)
            continue
        if tag.endswith("_comment"):
            continue
        attributes, attrs = attrs, ""
        if tag not in ITEMS:
            if tag not in ("token_tree", "attribute", "inner_attribute_item"):
                yield from declarations(child, scope, inherited)
            continue
        line = child.start_point.row + 1
        kind = ITEMS[tag]
        vis = next((item_text(n) for n in child.named_children if n.type == "visibility_modifier"), "")
        if tag == "use_declaration":
            if vis:
                for start, name in uses(child.child_by_field_name("argument")):
                    yield start, kind, scope + name, vis
            continue
        if tag == "macro_invocation":
            if child.parent.type in {"source_file", "declaration_list"}:
                yield line, kind, scope + item_text(child.child_by_field_name("macro")) + "!", "expand"
            continue
        name = item_text(child.child_by_field_name("name"))
        if tag == "impl_item":
            target = item_text(child.child_by_field_name("type"))
            trait = item_text(child.child_by_field_name("trait"))
            name = f"<{target} as {trait}>" if trait else target
            vis = "trait-impl" if trait else "inherent"
        elif tag == "macro_definition" and "macro_export" in attributes:
            vis = "pub"
        elif tag == "function_item" and re.search(r"#\[(?:\w+::)*(?:test|property_test|bench)(?:\]|\()", attributes):
            kind = "bench-case" if "bench" in attributes else "test"
        if not name:
            continue
        effective = vis or inherited or "private"
        yield line, kind, scope + name, effective
        if tag in ("struct_item", "enum_item", "enum_variant", "union_item",
                   "mod_item", "impl_item", "trait_item"):
            body = child.child_by_field_name("body")
            if body:
                inherited_vis = effective if tag in ("enum_item", "enum_variant", "trait_item") else ""
                if vis == "trait-impl":
                    inherited_vis = vis
                yield from declarations(body, scope + name + "::", inherited_vis)
        elif tag == "function_item":
            body = child.child_by_field_name("body")
            if body:
                yield from declarations(body, scope + name + "::")


def style_methods(lines):
    """Match the three GPUI style expansion loops including the auto restriction."""
    families = {"box": [], "corner": [], "border": []}
    suffixes = defaultdict(list)
    family = None
    for pos, line in enumerate(lines, 1):
        if direct := re.search(r"#visibility fn (\w+)", line):
            yield pos, direct[1]
        if section := re.search(r"^fn (\w+)_(prefixes|suffixes)\(", line):
            family = section[1].split("_")[0]
            if family not in families:
                family = "box"
        if prefix := re.search(r'^\s*prefix: "(\w+)"', line):
            families[family].append((pos, prefix[1], "auto_allowed: true" in lines[pos]))
        if suffix := re.search(r'^\s*suffix: "(\w+)"', line):
            suffixes[family].append(suffix[1])
    for family, prefixes in families.items():
        for pos, prefix, auto in prefixes:
            yield pos, prefix
            for suffix in suffixes[family]:
                if suffix != "auto" or auto:
                    yield pos, f"{prefix}_{suffix}"
                if family == "box" and suffix != "auto":
                    yield pos, f"{prefix}_neg_{suffix}"


def entries(path, data):
    lines = data.decode().splitlines()
    if path.name == "Cargo.toml":
        manifest = tomllib.loads(data.decode())
        package = manifest["package"]
        yield 1, "crate", package["name"], package.get("license", "see license file")
        for feature in manifest.get("features", {}):
            line = next(i for i, text in enumerate(lines, 1) if re.match(r"^" + re.escape(feature) + r"\s*=", text))
            yield line, "feature", feature, "Cargo"
        for target in ("example", "test", "bin", "bench"):
            for item in manifest.get(target, []):
                line = next(i for i, text in enumerate(lines, 1) if re.match(r'^name\s*=\s*"' + re.escape(item["name"]) + '"', text))
                yield line, target + "-target", item["name"], "Cargo"
        return
    if path.suffix == ".md":
        for i, line in enumerate(lines, 1):
            if matched := re.match(r"^#{1,5} (.+)", line):
                yield i, "guide", matched[1], "docs"
        return
    kind = "source"
    for key, label in (("examples", "example-source"), ("demos", "demo"), ("components", "widget-source"),
                       ("scenes", "visual-scene"), ("tests", "test-source"), ("benches", "benchmark")):
        if key in path.parts:
            kind = label
    yield 1, kind, path.stem, "file"
    if path.suffix == ".rs":
        root = RUST.parse(data).root_node
        yield from declarations(root)
        if root.has_error:
            stack = [root]
            while stack:
                node = stack.pop()
                if node.is_error or node.is_missing:
                    yield node.start_point.row + 1, "parse-gap", node.type, "review"
                elif node.has_error:
                    stack.extend(reversed(node.children))
        if path.as_posix() == "crates/gpui_macros/src/styles.rs":
            for pos, method in style_methods(lines):
                yield pos, "generated", "Styled::" + method, "pub"
        if path.name == "events.rs" and "gpui_platform_windows" in path.parts:
            for i, line in enumerate(lines, 1):
                if "=>" in line:
                    for event in re.findall(r"\bWM_\w+", line.split("=>")[0]):
                        yield i, "window-message", event, "handler"
    elif path.suffix in (".wgsl", ".hlsl", ".metal"):
        for i, line in enumerate(lines, 1):
            if func := re.match(r"^(?:(?:vertex|fragment|inline|static)\s+)*(?:\w+)\s+(\w+)\s*\(", line):
                yield i, "shader", func[1], "GPU"


def group_name(repo, path):
    if path.parts[0] != "crates":
        return repo + "-" + path.parts[0]
    crate = path.parts[1]
    if repo == "zed":
        return "zed-" + (crate if crate in ("ui", "workspace", "theme") else "companions")
    if crate == "gpui":
        if path.parts[2] != "src":
            return "gpui-samples"
        part = path.parts[3].split(".")[0]
        for group, modules in (
            ("elements", "elements element interactive view"),
            ("window", "window platform focus input gestures key_dispatch keymap action"),
            ("style", "geometry taffy style styled color colors transformation"),
            ("graphics", "text_system scene assets atlas asset_cache image_format svg_renderer path"),
        ):
            if part in modules.split():
                return "gpui-" + group
        return "gpui-core"
    if crate.startswith("gpui_platform_"):
        return crate.replace("_", "-")
    if crate.startswith("gpui_renderer_"):
        return "gpui-renderers"
    if crate in ("gpui_macros", "gpui_scheduler", "gpui_visual_tests"):
        return crate.replace("_", "-")
    return "gpui-companions"


def generate(roots):
    groups, seen = defaultdict(list), Counter()
    evidence = {}
    reviewed = Path(__file__).with_name("gpui_evidence.tsv")
    if reviewed.is_file():
        with reviewed.open(encoding="utf-8") as file:
            for row in csv.DictReader(file, delimiter="\t"):
                if row["status"] not in {"missing", "partial", "implemented", "verified"}:
                    raise ValueError(f"Unknown state {row['status']}")
                if row["id"] in evidence:
                    raise ValueError(f"Duplicate evidence {row['id']}")
                evidence[row["id"]] = [row[field] for field in FIELDS[4:8]]
    for repo, revision in REVISIONS.items():
        root = roots / repo
        if git(root, "rev-parse", "HEAD").decode().strip() != revision:
            raise ValueError(f"{root} must be checked out at {revision}")
        if git(root, "status", "--porcelain", "--untracked-files=no"):
            raise ValueError(f"Tracked changes under {root}")
        if repo == "zed":
            pin = tomllib.loads((root / "Cargo.toml").read_text(encoding="utf-8"))["workspace"]["dependencies"]["gpui"]
            if pin["rev"] != REVISIONS["gpui"]:
                raise ValueError("GPUI and Zed pins do not match")
        folders = (["crates", "docs/src", "website/demos/counter"] if repo == "gpui"
                   else ["crates/" + component for component in COMPANIONS])
        names = git(root, "ls-files", "-z", "--", *folders).decode().strip("\0").split("\0")
        for name in sorted(names):
            path = Path(name)
            if not (path.name == "Cargo.toml" or path.suffix in (".rs", ".metal", ".hlsl", ".wgsl", ".js", ".mjs")
                    or (name.startswith("docs/src/") and path.suffix == ".md")):
                continue
            group = group_name(repo, path)
            data = (root / path).read_bytes().replace(b"\r\n", b"\n")
            for line, kind, symbol, vis in entries(path, data):
                key = f"{repo}/{name}:{line}:{kind}"
                seen[key] += 1
                identifier = key if seen[key] == 1 else f"{key}.{seen[key]}"
                source = f"https://github.com/zed-industries/{repo}/blob/{revision}/{quote(name)}#L{line}"
                symbol = symbol.replace("\u2014", "-").replace("\t", " ")
                gap = {
                    "test": "Port case and compare behavior",
                    "parse-gap": "Inspect grammar recovery region",
                    "invocation": "Review expansion and callers",
                    "reexport": "Resolve alias and map public API",
                    "guide": "Extract documented behavior",
                    "example-source": "Port example or support code",
                    "visual-scene": "Render and compare per platform",
                    "benchmark": "Match workload and measure",
                    "generated": "Map utility to style property",
                }.get(kind, "Implement and test")
                state = evidence.pop(identifier, ["missing", "none", "none", gap])
                groups[group].append([identifier, kind, symbol, source, *state, vis])
    if evidence:
        raise ValueError(f"Stale evidence IDs: {list(evidence)}")
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path, help="Parent of gpui and zed checkouts")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    groups = generate(args.references)
    tables = inventory_tables("gpui") if args.check else nullcontext(OUT)
    with tables as directory:
        write_tables(groups, directory, args.check)


def write_tables(groups, directory, check):
    for name, rows in sorted(groups.items()):
        stream = io.StringIO()
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
        result = stream.getvalue().encode()
        path = directory / (name + ".tsv.xz")
        if check:
            if lzma.decompress(path.read_bytes()).replace(b"\r\n", b"\n") != result:
                raise SystemExit(f"Stale {path}")
        else:
            path.write_bytes(lzma.compress(result, preset=4))
        print(name, len(rows))
    print(Counter(row[1] for rows in groups.values() for row in rows))


if __name__ == "__main__":
    main()
