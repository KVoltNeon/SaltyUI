"""Build the Rune side of SaltyUI's port matrix without compiling any Rust.

Requires Python >= 3.11, tree-sitter==0.27.0, tree-sitter-rust==0.24.2.
Reads committed bytes through git archive, independent of worktree and CRLF.
"""
import argparse
from collections import Counter
import csv
import lzma
from hashlib import blake2b
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import tomllib
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from archived import inventory_tables

from tree_sitter import Language, Parser
import tree_sitter_rust

REV = "51fd90cb4d27dcfc0317040b0ed0053e9c358b75"
BASE = f"https://github.com/anomalyco/rune/blob/{REV}/"
OUT = Path(__file__).resolve().parents[2] / "inventory" / "rune"
parser = Parser(Language(tree_sitter_rust.language()))
columns = "id kind name source status replacement tests gaps".split()
counts, errors, ids = Counter(), [], set()
writers, handles, overrides = {}, [], {}
PLATFORMS = {
    "crates/rune-window/src/win32/mod.rs": "Win32",
    "crates/rune-window/src/macos/mod.rs": "macOS AppKit",
    "crates/rune-window/src/unix/wayland/mod.rs": "Linux Wayland",
    "crates/rune-window/src/unix/x11/mod.rs": "Linux X11",
    "crates/rune-window/src/web/mod.rs": "Web",
    "crates/rune/android/src/main/java/dev/rune/RuneView.kt": "Android",
    "ios/RuneView/Sources/RuneView/RuneHostView.swift": "iOS",
    "crates/rune-gpu/src/dx12/mod.rs": "DX12",
    "crates/rune-gpu/src/metal/mod.rs": "Metal",
    "crates/rune-gpu/src/vulkan/mod.rs": "Vulkan",
    "crates/rune-gpu/src/webgpu/mod.rs": "WebGPU",
    "crates/rune-gpu/src/noop/mod.rs": "Noop",
    "crates/rune-cpu-boot/src/lib.rs": "CPU startup and fallback",
}
DECL = {"function_item": "fn", "function_signature_item": "fn", "type_item": "type",
        "struct_item": "struct", "trait_item": "trait", "enum_item": "enum",
        "associated_type": "associated", "enum_variant": "variant", "field_declaration": "field",
        "macro_definition": "macro", "mod_item": "mod", "const_item": "const",
        "static_item": "static", "union_item": "union", "impl_item": "impl"}


def row(group, kind, name, path, line, gap="Port and test"):
    name = " ".join(name.split()).replace("\u2014", "-")
    key = f"{kind}:{path}:{line}:{name}"
    idx = "r" + blake2b(key.encode(), digest_size=8).hexdigest()
    if idx in ids:
        return
    ids.add(idx)
    if group not in writers:
        f = lzma.open(OUT / (group + ".tsv.xz"), "wt", encoding="utf-8", newline="", preset=4)
        handles.append(f)
        writers[group] = csv.writer(f, delimiter="\t", lineterminator="\n")
        writers[group].writerow(columns)
    state = overrides.pop(idx, ("missing", "-", "-", gap))
    writers[group].writerow((idx, kind, name, f"{BASE}{path}#L{line}", *state))
    counts[group] += 1


def label(node):
    return node.text.decode("utf-8") if node else ""


def exports(node, prefix=""):
    if node.type == "scoped_use_list":
        yield from exports(node.child_by_field_name("list"), prefix + label(node.child_by_field_name("path")) + "::")
    elif node.type == "use_list":
        for n in node.named_children:
            if n.type not in ("line_comment", "block_comment"):
                yield from exports(n, prefix)
    else:
        yield prefix + label(node)


def items(path, body, scope="", implicit=False, trait_impl=False):
    attrs = []
    column = 0
    visible = False
    for node in body.named_children:
        t = node.type
        if t in ("line_comment", "block_comment"):
            continue
        if t == "attribute_item":
            attrs.append(label(node))
            continue
        if t == "visibility_modifier":
            visible = label(node) == "pub"
            continue
        line = node.start_point.row + 1
        if body.type == "ordered_field_declaration_list":
            row("members" if visible or implicit else "internal-fields", "tuple", scope + str(column), path, line)
            column += 1
            visible = False
            attrs.clear()
            continue
        first = node.named_child(0) if node.named_child_count else None
        public = implicit or (first and first.type == "visibility_modifier" and label(first) == "pub")
        if t == "use_declaration" and public:
            for name in exports(node.child_by_field_name("argument")):
                row("exports", "reexport", scope + name, path, line)
        elif t == "foreign_mod_item":
            block = node.child_by_field_name("body")
            if block:
                items(path, block, scope)
        elif t == "expression_statement" and first and first.type == "macro_invocation":
            row("macros", "call", scope + label(first.child_by_field_name("macro")) + "!", path, line)
        elif t == "macro_invocation":
            row("macros", "call", scope + label(node.child_by_field_name("macro")) + "!", path, line)
        elif t in DECL:
            kind = DECL[t]
            name = label(node.child_by_field_name("name"))
            trait = node.child_by_field_name("trait") if t == "impl_item" else None
            if t == "impl_item":
                name = label(node.child_by_field_name("type"))
                if trait:
                    name = f"<{name} as {label(trait)}>"
            if kind == "macro":
                public = any("macro_export" in a for a in attrs)
            if kind == "fn" and any(re.search(r"(?:\[|::)(?:test|bench)\b", a) for a in attrs):
                group, kind = "behaviors", "test"
            elif t == "impl_item":
                group = "implementations"
            elif trait_impl:
                # Even a private type can implement a public trait and vice versa.
                # Neither a method's visibility nor its reachability follows from impl alone.
                group = "trait-members"
            elif kind in ("field", "variant"):
                group = "members" if public else "internal-fields"
            elif public:
                group = "widgets" if path.startswith("crates/rune-kit") else "public"
            else:
                group = "internal"
            row(group, kind, scope + name, path, line)
            block = node.child_by_field_name("body")
            if block and kind in ("mod", "impl", "trait", "struct", "enum", "variant", "union"):
                inherit = public and kind in ("trait", "enum", "variant")
                items(path, block, scope + name + "::", inherit, bool(trait))
        attrs.clear()


def recovered_declarations(path, src):
    """Reviewable exceptions for the pinned source. Keep macro invocation rows as well."""
    if path == "crates/rune-gpu/src/webgpu/bindings.rs":
        # tree-sitter-rust 0.24.2 recovers across opaque wasm-bindgen extern types.
        matches = 0
        for num, text in enumerate(src.decode().splitlines(), 1):
            if m := re.fullmatch(r"\s*pub type (Gpu\w*);", text):
                row("public", "type", m[1], path, num,
                    "Opaque wasm-bindgen extern type. Browser WebGPU contract unported.")
                matches += 1
        assert matches == 26
    elif path == "crates/rune-el/src/el/a11y.rs":
        # aria_enum! uses the input names unchanged and emits one helper per enum.
        lines = src.decode().splitlines()
        helper = next(i for i, s in enumerate(lines, 1) if "pub fn as_aria(" in s)
        enums = variants = 0
        gap = "Generated by aria_enum! Review ARIA serialization and host mappings."
        for num in range(lines.index("aria_enum! {") + 2, len(lines) + 1):
            text = lines[num - 1]
            if text == "}":
                break
            if m := re.match(r"\s*pub enum (\w+) \{", text):
                name = m[1]
                row("public", "enum", name, path, num, gap)
                row("public", "fn", name + "::as_aria", path, helper, gap)
                enums += 1
            elif m := re.match(r'\s*(\w+) => "', text):
                row("members", "variant", name + "::" + m[1], path, num, gap)
                variants += 1
        assert (enums, variants) == (4, 16)
    elif path == "crates/rune-edit/src/commands/selectors.rs":
        lines = src.decode().splitlines()
        call = lines.index("define_edit_cmds! {")
        methods = variants = fields = 0
        gap = "Generated by define_edit_cmds! Review command handling, selection and platform selector behavior."
        for num, text in enumerate(lines[:call], 1):
            s = text.strip()
            if s == "pub enum EditCmd {":
                row("public", "enum", "EditCmd", path, num, gap)
            elif m := re.match(r"(?:pub(?:\(super\))? )?(?:const )?fn (\w+)\(", s):
                group = "public" if s.startswith("pub ") else "internal"
                row(group, "fn", "EditCmd::" + m[1], path, num, gap)
                methods += 1
        for num, text in enumerate(lines[call + 1:], call + 2):
            if text == "}":
                break
            if m := re.match(r"\s*(paired_moves|extend_only_moves|units) \{", text):
                section = m[1]
            elif m := re.match(r'\s*(\w+) => (?:\[)?\"', text):
                name = "EditCmd::" + m[1]
                row("members", "variant", name, path, num, gap)
                variants += 1
                if section != "units":
                    row("members", "field", name + "::extend", path, num, gap)
                    fields += 1
        assert (methods, variants, fields) == (7, 41, 22)


def collect(path, src):
    if path == "LICENSE":
        (OUT / "LICENSE").write_bytes(src)
    if path == "THIRD_PARTY_NOTICES.md":
        # Only normalize typographic separators outside verbatim license blocks.
        (OUT / path).write_bytes(src.replace("\u2014".encode(), b"-"))
    if path in PLATFORMS:
        row("platforms", "platform", PLATFORMS[path], path, 1)
    if path.endswith(".rs"):
        tree = parser.parse(src)
        if tree.root_node.has_error:
            errors.append(BASE + path)
        items(path, tree.root_node)
        recovered_declarations(path, src)
    elif path.endswith("/Cargo.toml"):
        txt = src.decode()
        manifest = tomllib.loads(txt)
        name = manifest.get("package", {}).get("name")
        if name:
            kind = "example" if path.startswith("examples/") else "crate"
            row("packages", kind, name, path, 1)
            for feature in manifest.get("features", {}):
                key = re.compile(r'^\s*["\']?' + re.escape(feature) + r'["\']?\s*=')
                line = next((i for i, s in enumerate(txt.splitlines(), 1) if key.match(s)), 1)
                row("features", "feature", name + "/" + feature, path, line)
    elif path == "docs/api-index.md":
        for line in src.decode().splitlines():
            match = re.search(r"^- `([^`]+)`.*\[([^\]]+\.rs):(\d+)\]", line)
            if match:
                sig, file, num = match.groups()
                row("builders", "api", sig, file, num)
        assert counts["builders"] == 2111, counts
    elif path.startswith("changelog/unreleased/") and path.endswith(".md"):
        row("changes", "change", Path(path).stem, path, 1)
    elif path.endswith((".kt", ".m", ".swift", ".js", ".ts", ".tsx", ".wgsl", ".inc", ".h", ".java")):
        row("bindings", "file", path, path, 1)
        rx = r"^\s*(?:(?:export|public|private|internal|override|open|async|suspend|static|final|external|@\w+)\s+)*(?:fun|class|enum|func|protocol|interface|function|struct|fn|type|object)\s+(\w+)"
        for line, s in enumerate(src.decode().splitlines(), 1):
            m = re.match(rx, s)
            if m:
                row("bindings", "symbol", m[1], path, line)


def check_builder_evidence():
    """The same method in docs/api-index.md and the Rust AST must share evidence."""
    aliases = {}
    with lzma.open(OUT / "builders.tsv.xz", "rt", encoding="utf-8", newline="") as f:
        for item in csv.DictReader(f, delimiter="\t"):
            method = item["name"].partition("(")[0].split("::")[-1].partition("<")[0]
            aliases[item["source"], method] = item
    with lzma.open(OUT / "public.tsv.xz", "rt", encoding="utf-8", newline="") as f:
        for item in csv.DictReader(f, delimiter="\t"):
            if item["kind"] != "fn":
                continue
            alias = aliases.get((item["source"], item["name"].split("::")[-1]))
            if alias and any(item[k] != alias[k] for k in columns[4:]):
                raise ValueError(f"Conflicting builder evidence {alias['id']} and {item['id']}")


def generate(ref):
    OUT.mkdir(parents=True, exist_ok=True)
    with Path(__file__).with_name("rune_evidence.tsv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            assert r["status"] in ("partial", "implemented", "verified")
            assert r["id"] not in overrides
            overrides[r["id"]] = tuple(r[c] for c in columns[4:])
    cmd = ["git", "-c", "core.autocrlf=false", "-C", str(ref), "archive", "--format=tar", REV]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        with tarfile.open(mode="r|", fileobj=proc.stdout, bufsize=2**20) as tf:
            for member in tf:
                if member.isfile() and member.name.endswith((".rs", ".toml", ".md", "LICENSE", ".kt",
                        ".m", ".swift", ".js", ".ts", ".tsx", ".wgsl", ".inc", ".h", ".java")):
                    collect(member.name, tf.extractfile(member).read())
        if proc.wait():
            raise SystemExit("git archive failed")
    assert not overrides, f"Unknown matrix IDs: {list(overrides)}"
    assert counts["platforms"] == len(PLATFORMS)
    for f in handles:
        f.close()
    check_builder_evidence()
    (OUT / "syntax-review.txt").write_text("".join(p + "\n" for p in errors), encoding="utf8", newline="\n")
    print(counts, "total", len(ids), "source files with syntax recovery", len(errors))


def main():
    global OUT
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("checkout", type=Path)
    args.add_argument("--check", action="store_true", help="Regenerate to a temporary directory and compare")
    options = args.parse_args()
    if not options.check:
        return generate(options.checkout.resolve())
    expected = OUT
    with tempfile.TemporaryDirectory() as temp, inventory_tables("rune") as tables:
        OUT = Path(temp)
        generate(options.checkout.resolve())
        for file in sorted(OUT.iterdir()):
            original = expected / file.name
            if file.suffix == ".xz":
                same = lzma.decompress(file.read_bytes()) == lzma.decompress((tables / file.name).read_bytes())
            else:
                same = file.read_bytes() == original.read_bytes()
            if not same:
                raise SystemExit(f"Stale matrix file: {file.name}")


if __name__ == "__main__":
    main()

