"""Generate and validate components.json from shipped BLOOD sources and recipes."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import tarfile
from typing import Any, Mapping

SCHEMA_VERSION = 1

_CHAR_LIT = re.compile(r"'(?:\\(?:u\{[0-9a-fA-F]+\}|.)|[^'\\\n])'")
_FN_HEAD = re.compile(
    r"^(?P<vis>pub|priv)\s+fn\s+(?:(?P<owner>[A-Z][A-Za-z0-9_]*)\.)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?:<(?P<generics>[^>]*)>)?\s*\(",
    re.MULTILINE,
)
_STRUCT_HEAD = re.compile(r"^(?:pub|priv)\s+struct\s+([A-Z][A-Za-z0-9_]*)(?:<[^>]*>)?\s*\{", re.MULTILINE)
_ENUM_HEAD = re.compile(r"^(?:pub|priv)\s+enum\s+([A-Z][A-Za-z0-9_]*)(?:<[^>]*>)?\s*\{", re.MULTILINE)
_FIELD_LINE = re.compile(r"^\s*pub\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([^=\n]+?)(?:\s*=\s*(.+?))?\s*$")
_TEST_HEAD = re.compile(r'^\s*test\s+"((?:\\.|[^"\\])*)"\s*\{', re.MULTILINE)
_IMPL_APP_HEAD = re.compile(
    r"^\s*impl\s+(?:salty\.)?Application\s+for\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{",
    re.MULTILINE,
)
_VIEW_CALL = re.compile(r"\bsalty\.View\.([A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]*>)?\s*\(")
_ICON_CALL = re.compile(r"\bsalty\.Icon\.([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_STYLE_LIT = re.compile(r"\bsalty\.Style\s*\{")
_FORM_FIELD_LIT = re.compile(r"\bsalty\.FormField\s*\{")
_CHAIN_METHOD = re.compile(r"\s*\.([A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]*>)?\s*\(")


@dataclass(frozen=True)
class _FnDef:
    vis: str
    owner: str | None
    name: str
    generics: str | None
    params_src: str
    params: list[dict[str, Any]]
    return_type: str
    body: str
    doc: str
    source: str
    line: int
    start: int
    end: int


def _normalize_text(raw: bytes | str) -> str:
    text = raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else raw
    return text.replace("\r\n", "\n")


def _strip_comments(text: str) -> str:
    """Remove // and /* */ comments while preserving string literals and line numbers."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            out.append(ch)
            i += 1
            while i < n:
                c = text[i]
                out.append(c)
                i += 1
                if c == "\\" and i < n:
                    out.append(text[i])
                    i += 1
                elif c == '"':
                    break
        elif ch == "'":
            match = _CHAR_LIT.match(text, i)
            if match:
                out.append(match.group(0))
                i = match.end()
            else:
                out.append(ch)
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _find_matching(text: str, start: int, open_ch: str, close_ch: str) -> int:
    if start < 0 or start >= len(text) or text[start] != open_ch:
        raise ValueError(f"Expected '{open_ch}' at offset {start}")
    depth = 0
    i = start
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < n:
                c = text[i]
                i += 1
                if c == "\\" and i < n:
                    i += 1
                elif c == '"':
                    break
            continue
        if ch == "'":
            match = _CHAR_LIT.match(text, i)
            if match:
                i = match.end()
                continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError(f"Unclosed '{open_ch}' at offset {start}")


def _split_top_level(text: str, sep: str = ",", *, angles: bool = False) -> list[str]:
    parts: list[str] = []
    start = 0
    paren = 0
    brace = 0
    bracket = 0
    angle = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < n:
                c = text[i]
                i += 1
                if c == "\\" and i < n:
                    i += 1
                elif c == '"':
                    break
            continue
        if ch == "'":
            match = _CHAR_LIT.match(text, i)
            if match:
                i = match.end()
                continue
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif angles and ch == "<":
            angle += 1
        elif angles and ch == ">" and angle > 0:
            angle -= 1
        elif ch == sep and paren == 0 and brace == 0 and bracket == 0 and angle == 0:
            parts.append(text[start:i].strip())
            start = i + 1
        i += 1
    tail = text[start:].strip()
    if tail or parts:
        parts.append(tail)
    return [p for p in parts if p]


def _find_top_level(text: str, target: str, *, angles: bool = False) -> int:
    paren = 0
    brace = 0
    bracket = 0
    angle = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < n:
                c = text[i]
                i += 1
                if c == "\\" and i < n:
                    i += 1
                elif c == '"':
                    break
            continue
        if ch == "'":
            match = _CHAR_LIT.match(text, i)
            if match:
                i = match.end()
                continue
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif angles and ch == "<":
            angle += 1
        elif angles and ch == ">" and angle > 0:
            angle -= 1
        elif ch == target and paren == 0 and brace == 0 and bracket == 0 and angle == 0:
            return i
        i += 1
    return -1


def _parse_literal(expr: str) -> Any:
    value = expr.strip()
    if value == "true":
        return True
    if value == "false":
        return False
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1]
    if re.fullmatch(r"0x[0-9a-fA-F]+", value):
        return value.lower()
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    if re.fullmatch(r"-?\d+\.\d+", value):
        return float(value)
    m_variant = re.fullmatch(r"\.([A-Z][A-Za-z0-9_]*)", value)
    if m_variant:
        return m_variant.group(1)
    m_named = re.fullmatch(r"\.([A-Z][A-Za-z0-9_]*)\s*\{(.*)\}", value, re.DOTALL)
    if m_named:
        result: dict[str, Any] = {"curve": m_named.group(1)}
        for item in _split_top_level(m_named.group(2), ","):
            colon = _find_top_level(item, ":")
            if colon < 0:
                raise ValueError(f"Malformed named literal field '{item}' in '{value}'")
            result[item[:colon].strip()] = _parse_literal(item[colon + 1 :])
        return result
    m_struct = re.fullmatch(r"\.\{(.*)\}", value, re.DOTALL)
    if m_struct:
        inner = m_struct.group(1).strip()
        if not inner:
            return {}
        result = {}
        for item in _split_top_level(inner, ","):
            colon = _find_top_level(item, ":")
            if colon < 0:
                raise ValueError(f"Malformed struct literal field '{item}' in '{value}'")
            result[item[:colon].strip()] = _parse_literal(item[colon + 1 :])
        return result
    return value


def _parse_params(params_src: str) -> list[dict[str, Any]]:
    if not params_src.strip():
        return []
    params: list[dict[str, Any]] = []
    for raw in _split_top_level(params_src, ",", angles=True):
        eq = _find_top_level(raw, "=", angles=True)
        if eq >= 0:
            lhs = raw[:eq].strip()
            default_val = _parse_literal(raw[eq + 1 :])
            required = False
        else:
            lhs = raw.strip()
            default_val = None
            required = True
        while True:
            if lhs.startswith("move "):
                lhs = lhs[5:].strip()
            elif lhs.startswith("mut "):
                lhs = lhs[4:].strip()
            else:
                break
        colon = _find_top_level(lhs, ":", angles=True)
        if colon < 0:
            raise ValueError(f"Malformed parameter '{raw}'")
        name = lhs[:colon].strip()
        ptype = lhs[colon + 1 :].strip()
        entry: dict[str, Any] = {"name": name, "type": ptype, "required": required}
        if not required:
            entry["default"] = default_val
        params.append(entry)
    return params


def _extract_doc(raw_lines: list[str], line_idx: int) -> str:
    docs: list[str] = []
    k = line_idx - 1
    while k >= 0:
        stripped = raw_lines[k].lstrip()
        if stripped.startswith("///"):
            docs.append(stripped[3:].strip())
            k -= 1
        elif stripped.startswith("@"):
            k -= 1
        else:
            break
    docs.reverse()
    return " ".join(part for part in docs if part)


def _parse_functions(raw_text: str, source_path: str) -> list[_FnDef]:
    text = _normalize_text(raw_text)
    raw_lines = text.split("\n")
    clean = _strip_comments(text)
    functions: list[_FnDef] = []
    for match in _FN_HEAD.finditer(clean):
        open_paren = match.end() - 1
        close_paren = _find_matching(clean, open_paren, "(", ")")
        pos = close_paren + 1
        n = len(clean)
        while pos < n and clean[pos].isspace():
            pos += 1
        ret_type = ""
        if clean.startswith("->", pos):
            pos += 2
            while pos < n and clean[pos].isspace():
                pos += 1
            ret_start = pos
            angle = 0
            paren = 0
            bracket = 0
            while pos < n:
                c = clean[pos]
                if c == "<":
                    angle += 1
                elif c == ">" and angle > 0:
                    angle -= 1
                elif c == "(":
                    paren += 1
                elif c == ")":
                    paren -= 1
                elif c == "[":
                    bracket += 1
                elif c == "]":
                    bracket -= 1
                elif angle == 0 and paren == 0 and bracket == 0:
                    if c == "{":
                        break
                    if (clean.startswith("needs", pos) or clean.startswith("fails", pos)) and (
                        pos == ret_start or clean[pos - 1].isspace()
                    ):
                        after = pos + 5
                        if after < n and (clean[after].isspace() or clean[after] == "{"):
                            break
                pos += 1
            ret_type = clean[ret_start:pos].strip()
        while pos < n:
            while pos < n and clean[pos].isspace():
                pos += 1
            if clean.startswith("needs", pos) or clean.startswith("fails", pos):
                after = pos + 5
                if after < n and (clean[after].isspace() or clean[after] == "{"):
                    brace = clean.find("{", after)
                    if brace < 0:
                        raise ValueError(f"Expected '{{' after effect clause in {source_path}")
                    pos = _find_matching(clean, brace, "{", "}") + 1
                    continue
            break
        if pos >= n or clean[pos] != "{":
            continue
        open_brace = pos
        close_brace = _find_matching(clean, open_brace, "{", "}")
        line_idx = clean.count("\n", 0, match.start())
        params_src = clean[open_paren + 1 : close_paren]
        functions.append(
            _FnDef(
                vis=match.group("vis"),
                owner=match.group("owner"),
                name=match.group("name"),
                generics=match.group("generics"),
                params_src=params_src,
                params=_parse_params(params_src),
                return_type=ret_type,
                body=clean[open_brace + 1 : close_brace],
                doc=_extract_doc(raw_lines, line_idx),
                source=source_path,
                line=line_idx + 1,
                start=match.start(),
                end=close_brace + 1,
            )
        )
    return functions


def _parse_struct(text: str, name: str) -> dict[str, tuple[str, Any]]:
    clean = _strip_comments(_normalize_text(text))
    for match in _STRUCT_HEAD.finditer(clean):
        if match.group(1) != name:
            continue
        open_brace = match.end() - 1
        close_brace = _find_matching(clean, open_brace, "{", "}")
        body = clean[open_brace + 1 : close_brace]
        fields: dict[str, tuple[str, Any]] = {}
        for line in body.split("\n"):
            m_field = _FIELD_LINE.match(line)
            if not m_field:
                continue
            fname = m_field.group(1)
            ftype = m_field.group(2).strip()
            default = _parse_literal(m_field.group(3)) if m_field.group(3) is not None else None
            fields[fname] = (ftype, default)
        return fields
    raise ValueError(f"Struct '{name}' not found in shipped BLOOD source")


def _parse_enum(text: str, name: str) -> list[str]:
    clean = _strip_comments(_normalize_text(text))
    for match in _ENUM_HEAD.finditer(clean):
        if match.group(1) != name:
            continue
        open_brace = match.end() - 1
        close_brace = _find_matching(clean, open_brace, "{", "}")
        body = clean[open_brace + 1 : close_brace]
        variants: list[str] = []
        start = 0
        paren = 0
        brace = 0
        for i, ch in enumerate(body):
            if ch == "(":
                paren += 1
            elif ch == ")":
                paren -= 1
            elif ch == "{":
                brace += 1
            elif ch == "}":
                brace -= 1
            elif ch in ",\n" and paren == 0 and brace == 0:
                piece = body[start:i].strip()
                if piece:
                    variants.append(piece)
                start = i + 1
        tail = body[start:].strip()
        if tail:
            variants.append(tail)
        return variants
    raise ValueError(f"Enum '{name}' not found in shipped BLOOD source")


def _variant_names(variants: list[str]) -> list[str]:
    names: list[str] = []
    for item in variants:
        match = re.match(r"([A-Z][A-Za-z0-9_]*)", item)
        if not match:
            raise ValueError(f"Malformed enum variant '{item}'")
        names.append(match.group(1))
    return names


def _extract_kinds(expr: str) -> list[str]:
    return re.findall(r"\.([A-Z][A-Za-z0-9_]*)", expr)


def _extract_negated_kind_expr(body: str, anchor: str) -> list[str]:
    match = re.search(anchor, body)
    if not match:
        raise ValueError(f"Expected validator pattern '{anchor}' not found")
    open_paren = match.end() - 1
    close_paren = _find_matching(body, open_paren, "(", ")")
    return _extract_kinds(body[open_paren + 1 : close_paren])


def _require_match(pattern: str, text: str, label: str, flags: int = 0) -> re.Match[str]:
    match = re.search(pattern, text, flags)
    if not match:
        raise ValueError(f"Expected validator pattern for {label} not found")
    return match


def _resolve_curve_expr(expr: str, motion_defaults: dict[str, Any]) -> dict[str, Any]:
    text = expr.strip()
    m_ref = re.fullmatch(r"theme\.motion\.([a-z_]+)", text)
    if m_ref:
        key = m_ref.group(1)
        val = motion_defaults[key]
        if isinstance(val, dict):
            return {"default_key": key, **val}
        return {"default_key": key, "value": val}
    m_tween = re.fullmatch(
        r"(?:Curve)?\.?Tween\s*\{\s*seconds:\s*([^,}]+),\s*easing:\s*\.([A-Za-z0-9_]+)\s*\}",
        text,
    )
    if m_tween:
        sec_expr = m_tween.group(1).strip()
        easing = m_tween.group(2)
        m_sec = re.fullmatch(r"(?:[a-z_]+\.)*motion\.([a-z_]+)", sec_expr)
        if m_sec:
            key = m_sec.group(1)
            return {"curve": "Tween", "seconds": motion_defaults[key], "default_key": key, "easing": easing}
        return {"curve": "Tween", "seconds": _parse_literal(sec_expr), "easing": easing}
    raise ValueError(f"Unrecognized transition curve expression: {text}")


def read_tar_files(tar_bytes: bytes) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as bundle:
        for entry in bundle.getmembers():
            if entry.isfile():
                extracted = bundle.extractfile(entry)
                if extracted is None:
                    raise ValueError(f"Unreadable archive member: {entry.name}")
                files[entry.name] = extracted.read()
    return files


def _resolve_view_kind(fn: _FnDef, ctors_by_name: dict[str, _FnDef], valid_kinds: set[str], seen: set[str] | None = None) -> str:
    m_kind = re.search(r"\bkind\s*:\s*\.([A-Z][A-Za-z0-9_]*)", fn.body)
    if m_kind:
        kind = m_kind.group(1)
        if kind not in valid_kinds:
            raise ValueError(f"View.{fn.name} uses unknown ViewKind '.{kind}'")
        return kind
    # View and El can share a private factory. Follow only functions known
    # to return a View and keep those factories out of the public catalog.
    calls = re.findall(r"(?<![\w.])((?:View\.)?[a-z_][A-Za-z0-9_]*)\s*\(", fn.body)
    delegates = [name for name in calls if name.startswith("View.") or name in ctors_by_name]
    if not delegates:
        raise ValueError(f"Cannot resolve ViewKind for View.{fn.name}")
    target = delegates[-1]
    visited = set() if seen is None else set(seen)
    if target in visited or target not in ctors_by_name:
        raise ValueError(f"Cannot resolve delegated {target} from {fn.name}")
    visited.add(target)
    return _resolve_view_kind(ctors_by_name[target], ctors_by_name, valid_kinds, visited)


def _is_form_field(fn: _FnDef) -> bool:
    return re.search(r"\bform_field\s*(?:=|:)\s*true\b", fn.body) is not None


def _extract_validators(fns_by_key: dict[tuple[str | None, str], _FnDef], src_texts: dict[str, str], motion_defaults: dict[str, Any]) -> dict[str, Any]:
    validate_fn = fns_by_key[(None, "validate_tree")]
    visual_fn = fns_by_key[(None, "visual_content")]
    actions_fn = fns_by_key[(None, "valid_actions")]
    choice_issue_fn = fns_by_key[(None, "choice_issue")]
    marker_fn = fns_by_key[(None, "segment_marker")]
    form_field_check_fn = fns_by_key[(None, "check_form_field")]
    editor_slot_fn = fns_by_key[(None, "editor_slot")]
    bind_fn = fns_by_key[(None, "bind_action")]
    parse_icon_fn = fns_by_key[(None, "parse_icon")]
    icon_valid_fn = fns_by_key[("Icon", "valid")]
    slider_valid_fn = fns_by_key[("Slider", "valid")]
    transition_fn = fns_by_key[("Frame", "transition")]
    reveal_fn = fns_by_key[("Frame", "reveal")]
    panel_pose_fn = fns_by_key.get((None, "panel_pose"))
    switch_fn = fns_by_key[(None, "paint_switch")]
    check_bindings = fns_by_key[(None, "check_bindings")]
    render_view_fn = fns_by_key[(None, "render_view")]
    refresh_fn = fns_by_key[("Frame", "set_refresh_rate")]
    motion_to_fn = fns_by_key[("Motion", "to")]
    edit_apply_fn = fns_by_key[("EditSurface", "apply")]
    edit_allow_fn = fns_by_key[("EditSurface", "allow_button")]
    edit_size_fn = fns_by_key[(None, "editable_size")]
    edit_group_fn = fns_by_key[(None, "editable_group")]
    edit_name_fn = fns_by_key[(None, "edit_name")]
    edit_label_fn = fns_by_key[(None, "edit_label")]
    update_view_fn = fns_by_key[(None, "update_view")]
    ramp_fn = fns_by_key[(None, "record_ramp")]
    draw_measured_fn = fns_by_key[(None, "draw_measured")]

    max_depth = int(_require_match(r"if\s+depth\s*>\s*(\d+)", validate_fn.body, "max_depth").group(1))
    _require_match(r"if requires_action\(v\)", check_bindings.body, "required actions")
    _require_match(r"if accepts_action\(v\) && !has_name\(v.caption\)", validate_fn.body, "control labels")
    _require_match(r"!v.message.is_empty\(\) && !accepts_action\(v\)", validate_fn.body, "bindable actions")
    required_actions = _extract_kinds(fns_by_key[(None, "requires_action")].body)
    accepts = fns_by_key[(None, "accepts_action")].body
    _require_match(r"requires_action\(v\) \|\| v.kind is", accepts, "optional editor actions")
    action_bindable_kinds = required_actions + _extract_kinds(accepts)
    m_icon_line = _require_match(
        r"if\s+\(([^\n]+?)\)\s*&&\s*!v\.icon\.valid\(\)",
        validate_fn.body,
        "icon_kinds",
    )
    icon_kinds = _extract_kinds(m_icon_line.group(1))
    reveal_children = int(
        _require_match(
            r"v\.kind\s+is\s+\.Reveal\b[^&\n]*&&\s*v\.children\.len\(\)\s*!=\s*(\d+)",
            validate_fn.body,
            "reveal_children",
        ).group(1)
    )
    visual_button_children = int(
        _require_match(
            r"v\.kind\s+is\s+\.VisualButton\s*&&\s*\(v\.children\.len\(\)\s*!=\s*(\d+)\s*\|\|\s*!visual_content",
            validate_fn.body,
            "visual_button_children",
        ).group(1)
    )
    visual_content_kinds = _extract_negated_kind_expr(
        visual_fn.body, r"!v\.message\.is_empty\(\)\s*\|\|\s*!\("
    )
    actions_child_kinds = _extract_negated_kind_expr(actions_fn.body, r"if\s+!\(")
    actions_primary_count = int(_require_match(r"count\s*==\s*(\d+)", actions_fn.body, "actions_primary_count").group(1))
    segmented_child_kinds = _extract_kinds(
        _require_match(r"item\.kind\s+is\s+([^\n)]+)", choice_issue_fn.body, "segmented_child_kinds").group(1)
    )
    segmented_selected_count = int(
        _require_match(r"count\s*!=\s*(\d+)", choice_issue_fn.body, "segmented_selected_count").group(1)
    )
    m_seg_anim = _require_match(
        r"f\.animate\(\s*key\s*,\s*(\d+)\s*,\s*[^,\n]+,\s*([^\n)]+)\)",
        marker_fn.body,
        "segmented_selection",
    )
    segmented_slot = int(m_seg_anim.group(1))
    segmented_curve = _resolve_curve_expr(m_seg_anim.group(2), motion_defaults)
    form_field_control_kinds = _extract_kinds(
        _require_match(
            r"v\.children\[(?:1|i)\]\.kind\s+is\s+([^\n)]+)",
            form_field_check_fn.body,
            "form_field_control_kinds",
        ).group(1)
    )
    m_ff_reserved = _require_match(
        r"if\s+name\s*==\s*([^\n{]+)",
        form_field_check_fn.body,
        "form_field_reserved_names",
    )
    form_field_reserved_names = re.findall(r'"([^"]+)"', m_ff_reserved.group(1))
    if not form_field_reserved_names:
        raise ValueError("Expected validator pattern for form_field_reserved_names not found")
    max_app_key = int(_require_match(r"key\s*<\s*(0x[0-9a-fA-F]+|\d+)", editor_slot_fn.body, "max_app_key").group(1), 0) - 1
    max_open_pickers = 1 if _require_match(r'reserve_view\([^)]*"\?open"\)', validate_fn.body, "max_open_pickers") else 0

    # Only the alternate-glyph constructor turns an Icon into a toggle.
    _require_match(r"let\s+toggle\s*=\s*\(v\.kind is \.Icon\)\s*&&\s*v\.alternate\.present\(\)",
                   bind_fn.body, "icon toggle binding")
    boolean_action_kinds = _extract_kinds(
        _require_match(r"boolean\s*:\s*toggle\s*\|\|\s*\(v\.kind\s+is\s+([^,\n}]+)\)",
                       bind_fn.body, "boolean_action_kinds").group(1)
    )
    _require_match(r"v\.field_data is \.Some\(field\) && !field\.read_only && !field\.masked\s*\{\s*route\.multiline", bind_fn.body,
                   "editable field binding")
    editor_action_kinds = _extract_kinds(
        _require_match(r"kind\s*:\s*(\.\w+),\s*field_data:", fns_by_key[("View", "field")].body, "editor_action_kinds").group(1)
    )
    range_action_kinds = _extract_kinds(
        _require_match(r"if\s+v\.kind\s+is\s+([^{\n]+)\{[^}]*\}\s*\{\s*route\.range", bind_fn.body, "range_action_kinds").group(1)
    )

    max_icon_path_bytes = int(_require_match(r"path\.len\(\)\s*>\s*(\d+)", parse_icon_fn.body, "max_icon_path_bytes").group(1))
    icon_offset_abs_max = float(
        _require_match(r"offset_x\.abs\(\)\s*>\s*([0-9.]+)", icon_valid_fn.body, "icon_offset_abs_max").group(1)
    )
    m_slider_bounds = _require_match(
        r"rect\.w\s*>\s*([0-9.]+)\s*&&\s*s\.rect\.h\s*>=\s*([0-9.]+)",
        slider_valid_fn.body,
        "slider_min_bounds",
    )
    slider_min_width = float(m_slider_bounds.group(1))
    slider_min_height = float(m_slider_bounds.group(2))

    # Motion transitions and slots from Frame.transition, Frame.reveal, render_view.
    m_slot_match = _require_match(r"match\s+property\s*\{", transition_fn.body, "transition_slots")
    slot_body = transition_fn.body[m_slot_match.end() : _find_matching(transition_fn.body, m_slot_match.end() - 1, "{", "}")]
    transition_slots = {k: int(v) for k, v in re.findall(r"\.([A-Z][A-Za-z0-9_]*)\s*=>\s*(\d+)", slot_body)}

    m_curve_match = _require_match(r"let\s+curve\s*=\s*match\s+property\s*\{", transition_fn.body, "transition_curves")
    curve_body = transition_fn.body[m_curve_match.end() : _find_matching(transition_fn.body, m_curve_match.end() - 1, "{", "}")]
    raw_transitions: dict[str, Any] = {}
    for line in curve_body.split("\n"):
        m_arm = re.match(r"\s*\.([A-Z][A-Za-z0-9_]*)\s*=>\s*(.+?)\s*$", line)
        if not m_arm:
            continue
        t_name = m_arm.group(1)
        raw_transitions[t_name] = {
            "slot": transition_slots[t_name],
            **_resolve_curve_expr(m_arm.group(2), motion_defaults),
        }
    transition_order = _variant_names(_parse_enum(src_texts["src/transitions.blood"], "Transition"))
    transitions = {name: raw_transitions[name] for name in transition_order}

    reveal_slot = int(_require_match(r"f\.presence\(key,\s*(\d+),", reveal_fn.body, "reveal_slot").group(1))
    toggle_slot = int(_require_match(
        r"f\.animate\(key,\s*(\d+),[^\n]*\.motion\.toggle\)", switch_fn.body, "toggle_slot"
    ).group(1))
    toggle_tempo = _require_match(
        rf"f\.animate_since\(key,\s*{toggle_slot},\s*goal,\s*Tempo\.(\w+)\.curve\(\)",
        switch_fn.body, "stock toggle tempo",
    ).group(1)
    toggle_stock = _parse_literal(_require_match(
        rf"\.{toggle_tempo}\s*=>\s*(\.\w+\s*\{{[^}}]+\}})", fns_by_key[("Tempo", "curve")].body,
        "stock toggle curve",
    ).group(1))
    reveal_slide_body = panel_pose_fn.body if panel_pose_fn is not None else reveal_fn.body
    reveal_slide_max = float(
        _require_match(r"std\.num\.min\(([0-9.]+),", reveal_slide_body, "reveal_slide_max").group(1)
    )
    layout_slot = int(_require_match(
        r"sample_rect\(mut f,\s*key,\s*(\d+),\s*local,\s*curve,", render_view_fn.body, "layout_reflow"
    ).group(1))
    layout_curve = _resolve_curve_expr(_require_match(
        r"v\.layout_curve\s*\?\?\s*(\.Tween[^}]+\})", render_view_fn.body, "layout_default"
    ).group(1), motion_defaults)

    m_hz = _require_match(
        r"hz\s*>=\s*(\d+)\s*&&\s*hz\s*<=\s*(\d+).*?else\s*\{\s*(\d+)u64\s*\}",
        refresh_fn.body,
        "refresh_hz",
        flags=re.DOTALL,
    )
    m_spring = _require_match(
        r"seconds\s*>=\s*([0-9.]+)\s*&&\s*seconds\s*<\s*([0-9.]+)\s*&&\s*bounce\s*>\s*(-?[0-9.]+)\s*&&\s*bounce\s*<\s*(-?[0-9.]+)",
        motion_to_fn.body,
        "spring_limits",
    )

    edit_schema = int(_require_match(r"batch\.schema\s*!=\s*(\d+)", edit_apply_fn.body, "edit_schema").group(1))
    max_batch_edits = int(_require_match(r"batch\.edits\.len\(\)\s*>\s*(\d+)", edit_apply_fn.body, "max_batch_edits").group(1))
    m_edit_size = _require_match(r"count\s*>=\s*(\d+)\s*\|\|\s*depth\s*>\s*(\d+)", edit_size_fn.body, "editable_size")
    max_id_bytes = int(_require_match(r"value\.len\(\)\s*<=\s*(\d+)", edit_name_fn.body, "max_id_bytes").group(1))
    max_label_bytes = int(_require_match(r"value\.len\(\)\s*<=\s*(\d+)", edit_label_fn.body, "max_label_bytes").group(1))
    max_spacing_dips = int(_require_match(r"gap\s*>\s*(\d+)\s*\|\|\s*padding\s*>\s*(\d+)", update_view_fn.body, "max_spacing_dips").group(1))
    max_button_choices = int(_require_match(r"s\.buttons\.len\(\)\s*>=\s*(\d+)", edit_allow_fn.body, "max_button_choices").group(1))
    editable_groups = _extract_kinds(_require_match(r"v\.kind\s+is\s+([^\n]+)", edit_group_fn.body, "editable_groups").group(1))
    edit_operations = _variant_names(_parse_enum(src_texts["src/edits.blood"], "ViewEdit"))

    max_gradient_stops = int(_require_match(r"stops\.len\(\)\s*>\s*(\d+)", ramp_fn.body, "max_gradient_stops").group(1))
    label_measure_passes = int(_require_match(r"for\s+_pass\s+in\s+0\.\.(\d+)", draw_measured_fn.body, "label_measure_passes").group(1))

    return {
        "max_depth": max_depth,
        "nonblank_label_kinds": action_bindable_kinds,
        "action_bindable_kinds": action_bindable_kinds,
        "icon_kinds": icon_kinds,
        "reveal_children": reveal_children,
        "visual_button_children": visual_button_children,
        "visual_content_kinds": visual_content_kinds,
        "actions_child_kinds": actions_child_kinds,
        "actions_primary_count": actions_primary_count,
        "segmented_child_kinds": segmented_child_kinds,
        "segmented_selected_count": segmented_selected_count,
        "segmented_slot": segmented_slot,
        "segmented_curve": segmented_curve,
        "form_field_control_kinds": form_field_control_kinds,
        "form_field_reserved_names": form_field_reserved_names,
        "max_app_key": max_app_key,
        "max_open_pickers": max_open_pickers,
        "boolean_action_kinds": boolean_action_kinds,
        "editor_action_kinds": editor_action_kinds,
        "range_action_kinds": range_action_kinds,
        "max_icon_path_bytes": max_icon_path_bytes,
        "icon_offset_abs_max": icon_offset_abs_max,
        "slider_min_width": slider_min_width,
        "slider_min_height": slider_min_height,
        "transitions": transitions,
        "reveal_slot": reveal_slot,
        "toggle_slot": toggle_slot,
        "toggle_stock": toggle_stock,
        "required_actions": required_actions,
        "reveal_slide_max": reveal_slide_max,
        "layout_slot": layout_slot,
        "layout_curve": layout_curve,
        "refresh_hz_min": int(m_hz.group(1)),
        "refresh_hz_max": int(m_hz.group(2)),
        # Frame stores the fallback period in nanoseconds, the catalog reports Hz.
        "refresh_hz_fallback": round(1_000_000_000 / int(m_hz.group(3))),
        "spring_seconds_min": float(m_spring.group(1)),
        "spring_seconds_max": float(m_spring.group(2)),
        "spring_bounce_min": float(m_spring.group(3)),
        "spring_bounce_max": float(m_spring.group(4)),
        "edit_schema": edit_schema,
        "max_batch_edits": max_batch_edits,
        "max_tree_nodes": int(m_edit_size.group(1)),
        "max_tree_depth": int(m_edit_size.group(2)),
        "max_id_bytes": max_id_bytes,
        "max_label_bytes": max_label_bytes,
        "max_spacing_dips": max_spacing_dips,
        "max_button_choices": max_button_choices,
        "editable_groups": editable_groups,
        "edit_operations": edit_operations,
        "max_gradient_stops": max_gradient_stops,
        "label_measure_passes": label_measure_passes,
    }


def _action_payload(kind: str, validators: dict[str, Any], fn: _FnDef | None = None) -> dict[str, Any]:
    if kind not in validators["action_bindable_kinds"]:
        return {"bindable": False}
    # Only the alternate assigned to the returned button affects its route.
    if kind in validators["boolean_action_kinds"] or (
        kind == "Icon" and fn and re.search(
            r"(?m)^[ \t]*(\w+)\.alternate\s*=\s*\w+\.clone\(\)\s+move\s+\1\s*\Z", fn.body
        )
    ):
        return {"bindable": True, "payload": "Change.Checked(bool)"}
    if kind in validators["range_action_kinds"]:
        return {"bindable": True, "payload": "Change.Range(f32)", "helper": "Frame.slider_change"}
    if kind in validators["editor_action_kinds"]:
        return {"bindable": True, "payload": "Change.Text(str)", "helper": "Field.handle"}
    if kind == "Picker":
        return {"bindable": True, "payload": "Change.Press", "helper": "Picker.handle"}
    return {"bindable": True, "payload": "Change.Press"}


def _control_children(fn: _FnDef, kind: str, validators: dict[str, Any]) -> dict[str, Any]:
    param_types = [p["type"] for p in fn.params]
    if "Vec<View>" in param_types:
        info: dict[str, Any] = {"mode": "many"}
    elif "View" in param_types:
        info = {"mode": "one"}
    else:
        info = {"mode": "none"}

    if kind == "Segments":
        if info["mode"] != "many":
            raise ValueError(f"View.{fn.name} child signature disagrees with choice_issue")
        info["allowed_kinds"] = list(validators["segmented_child_kinds"])
        info["selected_count"] = validators["segmented_selected_count"]
    elif _is_form_field(fn):
        if info["mode"] != "one":
            raise ValueError(f"View.{fn.name} child signature disagrees with check_form_field")
        info["allowed_kinds"] = list(validators["form_field_control_kinds"])
        info["reserved_names"] = list(validators["form_field_reserved_names"])
    elif kind == "Reveal":
        if info["mode"] != "one" or validators["reveal_children"] != 1:
            raise ValueError(f"View.{fn.name} child signature disagrees with validate_tree")
    elif kind == "VisualButton":
        if info["mode"] != "one" or validators["visual_button_children"] != 1:
            raise ValueError(f"View.{fn.name} child signature disagrees with validate_tree")
        info["decorative_only"] = True
        info["allowed_kinds"] = list(validators["visual_content_kinds"])
    elif kind == "Artwork" and info["mode"] == "one":
        info["decorative_only"] = True
        info["allowed_kinds"] = list(validators["visual_content_kinds"])
    elif kind == "Actions":
        info["allowed_kinds"] = list(validators["actions_child_kinds"])
        info["primary_count"] = validators["actions_primary_count"]
    if 'View.heading("heading"' in fn.body:
        info["reserved_names"] = ["heading"]
    return info


def _control_motion(fn: _FnDef, kind: str) -> list[str]:
    if kind == "Segments":
        return ["feedback", "segmented", "layout_reflow"]
    # A captioned icon is a Button routed through Frame.icon_label.
    if kind == "Icon" or fn.name in ("button_with_icon", "icon_label"):
        return ["feedback", "Pulse", "layout_reflow", "button_scale", "playback"]
    if kind in ("Button", "VisualButton"):
        return ["feedback", "layout_reflow", "button_scale"]
    if kind == "Checkbox":
        return ["feedback", "check", "layout_reflow"]
    if kind == "Switch":
        return ["feedback", "toggle", "layout_reflow"]
    if kind == "Slider":
        return ["feedback", "layout_reflow"]
    if kind == "Field":
        return ["feedback", "release", "layout_reflow"]
    if kind == "Picker":
        return ["feedback", "check", "presence", "layout_reflow"]
    if kind == "Reveal":
        return ["reveal", "layout_reflow"]
    return ["layout_reflow"]


def _control_implicit_style(fn: _FnDef) -> dict[str, Any]:
    implicit: dict[str, Any] = {}
    if "s.text.role = .Heading" in fn.body:
        implicit["text.role"] = "Heading"
    if "s.text.overflow = .Wrap" in fn.body:
        implicit["text.overflow"] = "Wrap"
    if "s.text.role = .Caption" in fn.body:
        implicit["text.role"] = "Caption"
    if "resolved.pulse = true" in fn.body:
        implicit["pulse"] = True
    return implicit


def _control_constraints(fn: _FnDef, kind: str, validators: dict[str, Any]) -> list[str]:
    notes: list[str] = ["Nonempty local name without NUL"]
    if kind in validators["nonblank_label_kinds"]:
        notes.append("Nonblank visible or accessible label without NUL")
    if kind in validators["icon_kinds"] or "icon:" in fn.body:
        notes.append(f"Valid icon path up to {validators['max_icon_path_bytes']} bytes with positive view_box, finite stroke >= 0.0 and fill or positive stroke")
    if kind == "Artwork":
        notes.append("Nonempty local artwork path without NUL")
    if kind == "Grid":
        notes.append("Finite minimum column width > 0.0")
    if kind == "Actions":
        allowed = ", ".join(validators["actions_child_kinds"])
        notes.append(f"Children must be {allowed} with exactly {validators['actions_primary_count']} .Primary intent")
    if kind == "Segments":
        allowed = ", ".join(validators["segmented_child_kinds"])
        notes.append(
            f"Children must be {allowed} with exactly {validators['segmented_selected_count']} style.selected == true"
        )
    if _is_form_field(fn):
        notes.append("Nonblank visible or accessible label without NUL")
        allowed = ", ".join(validators["form_field_control_kinds"])
        notes.append(f"Control child must be {allowed}")
        reserved = ", ".join(f"'{name}'" for name in validators["form_field_reserved_names"])
        notes.append(f"Reserves child names {reserved} for generated label and supporting text")
        notes.append(
            "Nonblank options.error replaces options.help and marks the wrapped control invalid; options.required marks the label without running a validator"
        )
    if kind == "Reveal":
        notes.append(f"Exactly {validators['reveal_children']} child; optional restore matches an identified trigger")
    if kind == "VisualButton":
        notes.append("Exactly 1 decorative child subtree without bound actions")
    if kind == "Slider":
        notes.append(
            f"Finite value, min < max, finite max - min, step > 0.0; paint bounds w > {validators['slider_min_width']} and h >= {validators['slider_min_height']}"
        )
    if kind == "Field":
        notes.append(f"Unique positive app key <= {validators['max_app_key']}")
    if kind == "Picker":
        notes.append(
            f"Unique positive trigger and choice keys <= {validators['max_app_key']}; search key 0 or unique positive; max {validators['max_open_pickers']} open picker"
        )
    if 'View.heading("heading"' in fn.body:
        notes.append("Reserves child name 'heading' for the section title")
    if any(p["type"] == "Vec<View>" for p in fn.params):
        notes.append("Unique sibling names among direct children")
    return notes


def _validate_style_literal(
    inner: str,
    style_fields: set[str],
    text_style_fields: set[str],
    button_intents: set[str],
    where: str,
) -> None:
    stripped = inner.strip()
    if not stripped:
        return
    for entry in _split_top_level(stripped, ","):
        colon = _find_top_level(entry, ":")
        if colon < 0:
            field_name = entry.strip()
            value_src = ""
        else:
            field_name = entry[:colon].strip()
            value_src = entry[colon + 1 :].strip()
        if field_name not in style_fields:
            raise ValueError(f"Stale recipe {where}: unknown Style field '{field_name}'")
        if field_name == "intent" and value_src.startswith("."):
            variant = re.match(r"\.([A-Z][A-Za-z0-9_]*)", value_src)
            if not variant or variant.group(1) not in button_intents:
                raise ValueError(f"Stale recipe {where}: unknown ButtonIntent '{value_src}'")
        if field_name == "text":
            m_sub = re.fullmatch(r"\.\{(.*)\}", value_src, re.DOTALL)
            if m_sub:
                for sub_entry in _split_top_level(m_sub.group(1), ","):
                    sub_colon = _find_top_level(sub_entry, ":")
                    sub_name = sub_entry[:sub_colon].strip() if sub_colon >= 0 else sub_entry.strip()
                    if sub_name not in text_style_fields:
                        raise ValueError(f"Stale recipe {where}: unknown TextStyle field '{sub_name}'")


def _validate_form_field_literal(
    inner: str,
    form_field_fields: set[str],
    where: str,
) -> None:
    stripped = inner.strip()
    if not stripped:
        return
    for entry in _split_top_level(stripped, ","):
        colon = _find_top_level(entry, ":")
        field_name = entry[:colon].strip() if colon >= 0 else entry.strip()
        if field_name not in form_field_fields:
            raise ValueError(f"Stale recipe {where}: unknown FormField field '{field_name}'")


def _analyze_recipes(
    recipes: Mapping[str, bytes],
    controls_by_name: dict[str, dict[str, Any]],
    element_ctors: dict[str, _FnDef],
    view_methods: dict[str, _FnDef],
    icon_fns: dict[str, _FnDef],
    builtin_icons: list[str],
    validators: dict[str, Any],
    style_fields: set[str],
    text_style_fields: set[str],
    button_intents: set[str],
    form_field_fields: set[str],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    if not recipes:
        raise ValueError("At least one recipe file is required")

    recipe_entries: list[dict[str, Any]] = []
    control_pointers: dict[str, dict[str, Any]] = {}
    covered_icons: set[str] = set()
    # Prefer desk/recipes.blood pointers before desk/main.blood when a control appears in both.
    ordered_paths = sorted(recipes.keys(), key=lambda p: (0 if p.endswith("recipes.blood") else 1, p))

    for recipe_path in ordered_paths:
        raw_text = _normalize_text(recipes[recipe_path])
        clean = _strip_comments(raw_text)

        tests: list[dict[str, Any]] = []
        for m_test in _TEST_HEAD.finditer(clean):
            open_brace = m_test.end() - 1
            close_brace = _find_matching(clean, open_brace, "{", "}")
            tests.append({
                "name": m_test.group(1),
                "start": m_test.start(),
                "end": close_brace + 1,
                "body": clean[open_brace + 1 : close_brace],
            })
        if not tests:
            raise ValueError(f"Stale recipe {recipe_path}: no runnable test block found")

        file_fns = _parse_functions(raw_text, recipe_path)
        top_fns = {fn.name: fn for fn in file_fns if fn.owner is None}

        app_impls: list[dict[str, Any]] = []
        for m_impl in _IMPL_APP_HEAD.finditer(clean):
            open_brace = m_impl.end() - 1
            close_brace = _find_matching(clean, open_brace, "{", "}")
            app_impls.append({
                "type": m_impl.group(1),
                "start": m_impl.start(),
                "end": close_brace + 1,
                "body": clean[open_brace + 1 : close_brace],
            })

        # Map each helper function and Application impl to the test(s) that exercise it.
        fn_to_tests: dict[str, list[str]] = {name: [] for name in top_fns}
        app_tests: dict[str, list[str]] = {}
        for test in tests:
            queue: list[str] = []
            for name in top_fns:
                if re.search(rf"\b{re.escape(name)}\s*\(", test["body"]):
                    queue.append(name)
            visited: set[str] = set()
            while queue:
                current = queue.pop()
                if current in visited:
                    continue
                visited.add(current)
                fn_to_tests[current].append(test["name"])
                for nxt in top_fns:
                    if nxt not in visited and re.search(rf"\b{re.escape(nxt)}\s*\(", top_fns[current].body):
                        queue.append(nxt)

            # Attribute an Application to the object actually drawn. Recipes
            # bind it to a struct literal or to a helper returning the type.
            body = re.sub(r'"(?:\\.|[^"\\])*"', '""', test["body"])
            bindings = dict(re.findall(r"\blet\s+(\w+)\s*=\s*(\w+)\s*[{(]", body))
            for arg, receiver in re.findall(
                r"\b(?:salty\.)?(?:draw_at|draw|Application\.view)\s*\(\s*(\w+)|\b(\w+)\s*\.\s*view\s*\(", body
            ):
                name = arg or receiver
                origin = bindings.get(name, name)
                kind = top_fns[origin].return_type if origin in top_fns else origin
                owners = app_tests.setdefault(kind, [])
                if test["name"] not in owners:
                    owners.append(test["name"])

        # Validate explicit salty.Style { ... } literals anywhere in the recipe file.
        for m_style in _STYLE_LIT.finditer(clean):
            open_brace = m_style.end() - 1
            close_brace = _find_matching(clean, open_brace, "{", "}")
            line_no = clean.count("\n", 0, m_style.start()) + 1
            _validate_style_literal(
                clean[open_brace + 1 : close_brace],
                style_fields,
                text_style_fields,
                button_intents,
                f"{recipe_path}:{line_no}",
            )

        # Validate explicit salty.FormField { ... } literals anywhere in the recipe file.
        for m_form in _FORM_FIELD_LIT.finditer(clean):
            open_brace = m_form.end() - 1
            close_brace = _find_matching(clean, open_brace, "{", "}")
            line_no = clean.count("\n", 0, m_form.start()) + 1
            _validate_form_field_literal(
                clean[open_brace + 1 : close_brace],
                form_field_fields,
                f"{recipe_path}:{line_no}",
            )

        def _locate_owners(offset: int, line_no: int, what: str) -> tuple[list[str], str | None]:
            for test in tests:
                if test["start"] <= offset < test["end"]:
                    return [test["name"]], None
            for fn_name, fn in top_fns.items():
                if fn.start <= offset < fn.end:
                    matched_tests = fn_to_tests[fn_name]
                    if not matched_tests:
                        raise ValueError(
                            f"Stale recipe {recipe_path}:{line_no}: helper '{fn_name}' calling {what} is not exercised by any test"
                        )
                    return matched_tests, fn_name
            for impl in app_impls:
                if impl["start"] <= offset < impl["end"]:
                    if impl["type"] not in app_tests:
                        raise ValueError(
                            f"Stale recipe {recipe_path}:{line_no}: Application '{impl['type']}' calling {what} is not exercised by any test"
                        )
                    return app_tests[impl["type"]], f"{impl['type']}.view"
            raise ValueError(
                f"Stale recipe {recipe_path}:{line_no}: {what} is outside any test-exercised block"
            )

        def _validate_call(m_call, name, props, where):
            open_paren = m_call.end() - 1
            close_paren = _find_matching(clean, open_paren, "(", ")")
            args_src = clean[open_paren + 1 : close_paren]
            args = _split_top_level(args_src, ",", angles=False) if args_src.strip() else []
            # BLOOD can place a callback literal after the closing parenthesis.
            if props and props[-1]["type"].startswith("|"):
                callback = re.compile(r"\s*\{\s*(?:\w+\s*,\s*)*\w*\s*=>").match(clean, close_paren + 1)
                if callback:
                    args.append(callback.group())
            min_args = sum(1 for p in props if p["required"])
            max_args = len(props)
            if not (min_args <= len(args) <= max_args):
                raise ValueError(
                    f"Stale recipe {where}: salty.{name} expects {min_args}..{max_args} args, got {len(args)}"
                )
            for idx, prop in enumerate(props):
                if prop["type"] == "Style" and idx < len(args):
                    arg_text = args[idx].strip()
                    m_slit = re.fullmatch(r"\.\{(.*)\}", arg_text, re.DOTALL)
                    if m_slit:
                        _validate_style_literal(
                            m_slit.group(1), style_fields, text_style_fields, button_intents, where
                        )
                elif prop["type"] == "FormField" and idx < len(args):
                    arg_text = args[idx].strip()
                    m_flit = re.fullmatch(r"\.\{(.*)\}", arg_text, re.DOTALL)
                    if m_flit:
                        _validate_form_field_literal(m_flit.group(1), form_field_fields, where)
            return close_paren

        # First pass: inspect all salty.View.<name>(...) calls, arities, style literals, and chained methods.
        negative_spans: list[tuple[int, int]] = []
        view_occurrences: list[dict[str, Any]] = []
        for m_call in _VIEW_CALL.finditer(clean):
            name = m_call.group(1)
            line_no = clean.count("\n", 0, m_call.start()) + 1
            where = f"{recipe_path}:{line_no}"
            if name not in controls_by_name:
                raise ValueError(f"Stale recipe {where}: unknown View constructor 'salty.View.{name}'")
            control = controls_by_name[name]
            close_paren = _validate_call(m_call, f"View.{name}", control["props"], where)

            # Validate chained methods immediately following this call.
            pos = close_paren + 1
            is_validation_call = False
            while True:
                m_chain = _CHAIN_METHOD.match(clean, pos)
                if not m_chain:
                    break
                method = m_chain.group(1)
                if method not in view_methods:
                    raise ValueError(f"Stale recipe {where}: unknown View method '.{method}()'")
                m_open = m_chain.end() - 1
                m_close = _find_matching(clean, m_open, "(", ")")
                m_args_src = clean[m_open + 1 : m_close]
                m_args = _split_top_level(m_args_src, ",", angles=False) if m_args_src.strip() else []
                m_params = view_methods[method].params[1:]
                m_min = sum(1 for p in m_params if p["required"])
                m_max = len(m_params)
                if not (m_min <= len(m_args) <= m_max):
                    raise ValueError(
                        f"Stale recipe {where}: View.{method} expects {m_min}..{m_max} args, got {len(m_args)}"
                    )
                if method == "on" and not control["actions"]["bindable"]:
                    raise ValueError(
                        f"Stale recipe {where}: View.{name} (kind {control['kind']}) does not accept .on(...) actions"
                    )
                if method in ("valid", "issue"):
                    is_validation_call = True
                pos = m_close + 1

            prefix = clean[: m_call.start()].rstrip()
            is_negative = prefix.endswith("!") or is_validation_call
            if is_negative:
                negative_spans.append((m_call.start(), pos))

            owners, symbol = _locate_owners(m_call.start(), line_no, f"salty.View.{name}")
            view_occurrences.append({
                "name": name,
                "start": m_call.start(),
                "line": line_no,
                "tests": owners,
                "symbol": symbol,
                "negative": is_negative,
            })

        # Validate all salty.Icon.<name>(...) calls.
        for m_icon in _ICON_CALL.finditer(clean):
            name = m_icon.group(1)
            line_no = clean.count("\n", 0, m_icon.start()) + 1
            where = f"{recipe_path}:{line_no}"
            if name not in icon_fns:
                raise ValueError(f"Stale recipe {where}: unknown Icon constructor 'salty.Icon.{name}'")
            open_paren = m_icon.end() - 1
            close_paren = _find_matching(clean, open_paren, "(", ")")
            args_src = clean[open_paren + 1 : close_paren]
            args = _split_top_level(args_src, ",", angles=False) if args_src.strip() else []
            fn_def = icon_fns[name]
            min_args = sum(1 for p in fn_def.params if p["required"])
            max_args = len(fn_def.params)
            if not (min_args <= len(args) <= max_args):
                raise ValueError(
                    f"Stale recipe {where}: salty.Icon.{name} expects {min_args}..{max_args} args, got {len(args)}"
                )
            _locate_owners(m_icon.start(), line_no, f"salty.Icon.{name}")
            if name in builtin_icons and not any(a <= m_icon.start() < b for a, b in negative_spans):
                covered_icons.add(name)

        # Record positive recipe pointers and per-test recipe summaries.
        per_test_controls: dict[str, set[str]] = {t["name"]: set() for t in tests}
        per_test_symbol: dict[str, str | None] = {t["name"]: None for t in tests}
        for occ in view_occurrences:
            if occ["negative"] or any(a < occ["start"] < b for a, b in negative_spans):
                continue
            for owner in occ["tests"]:
                per_test_controls[owner].add(occ["name"])
                if occ["symbol"] and per_test_symbol[owner] is None:
                    per_test_symbol[owner] = occ["symbol"]
            if occ["name"] not in control_pointers:
                pointer: dict[str, Any] = {
                    "file": recipe_path,
                    "line": occ["line"],
                    "test": occ["tests"][0],
                }
                if occ["symbol"]:
                    pointer["symbol"] = occ["symbol"]
                control_pointers[occ["name"]] = pointer

        # Element recipes can exercise a complete screen without a View call.
        per_test_elements: dict[str, set[str]] = {t["name"]: set() for t in tests}
        for call in re.finditer(r"\bsalty\.(\w+)(?:<[^<>]+>)?\s*\(", clean):
            name = call.group(1)
            if name not in element_ctors:
                continue
            line_no = clean.count("\n", 0, call.start()) + 1
            _validate_call(call, name, element_ctors[name].params, f"{recipe_path}:{line_no}")
            owners, symbol = _locate_owners(call.start(), line_no, f"salty.{name}")
            for owner in owners:
                per_test_elements[owner].add(name)
                if symbol and not per_test_symbol[owner]:
                    per_test_symbol[owner] = symbol

        for test in tests:
            entry: dict[str, Any] = {
                "file": recipe_path,
                "test": test["name"],
                "command": "blood test",
                "controls": sorted(per_test_controls[test["name"]]),
                "elements": sorted(per_test_elements[test["name"]]),
            }
            if per_test_symbol[test["name"]]:
                entry["symbol"] = per_test_symbol[test["name"]]
            recipe_entries.append(entry)

    missing_controls = sorted(set(controls_by_name) - set(control_pointers))
    if missing_controls:
        raise ValueError(
            "Catalog missing runnable recipes for View constructors: " + ", ".join(missing_controls)
        )
    missing_icons = sorted(set(builtin_icons) - covered_icons)
    if missing_icons:
        raise ValueError(
            "Catalog missing runnable recipes for builtin icons: " + ", ".join(missing_icons)
        )

    return recipe_entries, control_pointers


def build(
    version: str,
    tar_bytes: bytes,
    recipes: Mapping[str, bytes],
    *,
    workspace: bytes | None = None,
) -> dict[str, Any]:
    """Generate a versioned component catalog bound to tar_bytes' SHA-256 digest."""
    digest = sha256(tar_bytes).hexdigest()
    files = read_tar_files(tar_bytes)
    if "package.blood" not in files:
        raise ValueError("Runtime archive missing package.blood")
    pkg_text = _normalize_text(files["package.blood"])
    m_pkg_name = _require_match(r'name:\s*"([^"]+)"', pkg_text, "package name")
    m_pkg_ver = _require_match(r'version:\s*"([^"]+)"', pkg_text, "package version")
    pkg_name = m_pkg_name.group(1)
    expected_version = "v" + m_pkg_ver.group(1)
    if expected_version != version:
        raise ValueError(f"Catalog version {version} does not match package.blood ({expected_version})")

    lock = Path(__file__).resolve().parents[2] / "upstream.lock.json"
    toolchain = json.loads(lock.read_bytes())["blood"]["version"]
    if workspace is not None:
        manifest = _strip_comments(_normalize_text(workspace))
        pins = re.findall(r'\btoolchain\s*:\s*"([^"]*)"', manifest)
        if len(pins) != 1 or not pins[0].strip():
            raise ValueError("Expected one toolchain pin in workspace.blood")
        if pins[0] != toolchain:
            raise ValueError(f"workspace.blood toolchain {pins[0]} does not match pinned BLOOD {toolchain}")

    src_texts = {
        path: _normalize_text(blob)
        for path, blob in sorted(files.items())
        if path.startswith("src/") and path.endswith(".blood")
    }
    if not src_texts:
        raise ValueError("Runtime archive contains no src/*.blood files")

    all_fns = [fn for path, text in src_texts.items() for fn in _parse_functions(text, path)]
    fns_by_key = {(fn.owner, fn.name): fn for fn in all_fns}

    def defaults(source: str, name: str) -> dict[str, Any]:
        fields = _parse_struct(src_texts[f"src/{source}.blood"], name)
        return {key: value for key, (_, value) in fields.items()}

    style_defaults = defaults("view", "Style")
    stock_scale = _require_match(
        r"button_layers\(widget\)\s*\{\s*widget\.press_scale\s*=\s*([\d.]+)",
        fns_by_key[(None, "render_view")].body, "stock button press scale",
    )
    text_style_defaults = defaults("typography", "TextStyle")
    motion_defaults = defaults("widgets", "WidgetMotion")
    form_field_struct = _parse_struct(src_texts["src/form_field.blood"], "FormField")
    theme_struct = _parse_struct(src_texts["src/widgets.blood"], "WidgetTheme")

    literal_metrics = {k: v for k, (t, v) in theme_struct.items() if t == "f32" or k == "button_weight"}
    color_roles = [k for k, (t, _v) in theme_struct.items() if t == "u32" and k != "button_weight"]
    light = fns_by_key[("WidgetTheme", "light")]
    desktop_metrics = {k: float(v) for k, v in re.findall(r"([a-z_]+):\s*([0-9.]+)\s*[,}]", light.body)}
    def density(name):
        body = fns_by_key[("WidgetTheme", name)].body
        return {k: float(v) for k, v in re.findall(r"t\.([a-z_]+)\s*=\s*([0-9.]+)", body)}

    palettes = [
        name for name in ("light", "dark") if ("WidgetTheme", name) in fns_by_key
    ]

    enums = {
        "ButtonIntent": _parse_enum(src_texts["src/widgets.blood"], "ButtonIntent"),
        "TextRole": _parse_enum(src_texts["src/typography.blood"], "TextRole"),
        "FontFamily": _parse_enum(src_texts["src/typography.blood"], "FontFamily"),
        "TextOverflow": _parse_enum(src_texts["src/typography.blood"], "TextOverflow"),
        "Alignment": _parse_enum(src_texts["src/composition.blood"], "Alignment"),
        "IconColor": _parse_enum(src_texts["src/icons.blood"], "IconColor"),
        "Transition": _parse_enum(src_texts["src/transitions.blood"], "Transition"),
        "LoaderMode": _parse_enum(src_texts["src/loading.blood"], "LoaderMode"),
        "AccessibleRole": _parse_enum(src_texts["src/services.blood"], "AccessibleRole"),
        "Change": _parse_enum(src_texts["src/actions.blood"], "Change"),
        "MenuReply": _parse_enum(src_texts["src/menu.blood"], "MenuReply"),
        "PadKey": _parse_enum(src_texts["src/number_field.blood"], "PadKey"),
        "ShortcutReply": _parse_enum(src_texts["src/shortcut.blood"], "ShortcutReply"),
        "PickerReply": _parse_enum(src_texts["src/picker.blood"], "PickerReply"),
        "CalendarReply": _parse_enum(src_texts["src/calendar.blood"], "CalendarReply"),
        "ColorReply": _parse_enum(src_texts["src/color_picker.blood"], "ColorReply"),
        "DateOrder": _parse_enum(src_texts["src/date_time.blood"], "DateOrder"),
        "DateSeparator": _parse_enum(src_texts["src/date_time.blood"], "DateSeparator"),
        "DateTimeKind": _parse_enum(src_texts["src/date_field.blood"], "DateTimeKind"),
        "DateTimeReply": _parse_enum(src_texts["src/date_field.blood"], "DateTimeReply"),
        "DialogPlacement": _parse_enum(src_texts["src/overlay.blood"], "DialogPlacement"),
        "PopoverSide": _parse_enum(src_texts["src/composition.blood"], "PopoverSide"),
        "RowReply": _parse_enum(src_texts["src/table.blood"], "RowReply"),
        "TabLayout": _parse_enum(src_texts["src/tabs.blood"], "TabLayout"),
        "TabReply": _parse_enum(src_texts["src/tabs.blood"], "TabReply"),
        "ToastReply": _parse_enum(src_texts["src/toasts.blood"], "ToastReply"),
    }
    valid_kinds = set(_variant_names(_parse_enum(src_texts["src/view.blood"], "ViewKind")))

    validators = _extract_validators(fns_by_key, src_texts, motion_defaults)

    # Discover every public View constructor and View method across all shipped src/*.blood files.
    view_ctors: dict[str, _FnDef] = {}
    view_methods: dict[str, _FnDef] = {}
    for fn in all_fns:
        if fn.vis != "pub" or fn.owner != "View":
            continue
        is_receiver = bool(fn.params and fn.params[0]["type"] == "View")
        if not is_receiver and fn.return_type == "View":
            view_ctors[fn.name] = fn
        elif is_receiver:
            view_methods[fn.name] = fn

    if not view_ctors:
        raise ValueError("No public View constructors found in shipped BLOOD source")

    # Discover every public Icon constructor and builtin glyph.
    icon_ctors: list[dict[str, Any]] = []
    icon_fns: dict[str, _FnDef] = {}
    builtin_icons: list[str] = []
    for fn in all_fns:
        if fn.vis != "pub" or fn.owner != "Icon" or fn.return_type != "Icon":
            continue
        if fn.params and fn.params[0]["type"] == "Icon":
            continue
        icon_fns[fn.name] = fn
        if not fn.params:
            builtin_icons.append(fn.name)
        else:
            icon_ctors.append({"name": fn.name, "props": fn.params})
    builtin_icons.sort()
    icon_ctors.sort(key=lambda item: item["name"])

    factories = {f"View.{name}": fn for name, fn in view_ctors.items()}
    factories.update({fn.name: fn for fn in all_fns
                      if fn.vis == "priv" and not fn.owner and fn.return_type == "View"})
    controls_by_name: dict[str, dict[str, Any]] = {}
    for name in sorted(view_ctors):
        fn = view_ctors[name]
        kind = _resolve_view_kind(fn, factories, valid_kinds)
        entry: dict[str, Any] = {
            "name": name,
            # Keep the public v1 row classification for the dedicated segmented layout.
            "kind": "Row" if kind == "Segments" else kind,
            "source": fn.source,
            "props": fn.params,
            "children": _control_children(fn, kind, validators),
            "actions": _action_payload(kind, validators, fn),
            "motion": _control_motion(fn, kind),
            "decorative_in_visual_button": (
                kind in validators["visual_content_kinds"]
                and not _is_form_field(fn)
            ),
            "constraints": _control_constraints(fn, kind, validators),
        }
        if any(p["type"] == "FormField" for p in fn.params):
            entry["options"] = [
                {"name": fname, "type": ftype, "default": fdefault}
                for fname, (ftype, fdefault) in form_field_struct.items()
            ]
        if fn.doc:
            entry["doc"] = fn.doc
        implicit = _control_implicit_style(fn)
        if implicit:
            entry["implicit_style"] = implicit
        controls_by_name[name] = entry

    element_ctors = {fn.name: fn for fn in all_fns if fn.vis == "pub" and fn.owner is None and fn.return_type == "El"}
    recipe_entries, control_pointers = _analyze_recipes(
        recipes,
        controls_by_name,
        element_ctors,
        view_methods,
        icon_fns,
        builtin_icons,
        validators,
        set(style_defaults),
        set(text_style_defaults),
        set(_variant_names(enums["ButtonIntent"])),
        set(form_field_struct),
    )

    controls: list[dict[str, Any]] = []
    for name in sorted(controls_by_name):
        item = controls_by_name[name]
        item["recipe"] = control_pointers[name]
        controls.append(item)

    modifiers: dict[str, Any] = {}
    for name in sorted(view_methods):
        fn = view_methods[name]
        generics = f"<{fn.generics}>" if fn.generics else ""
        params_clean = " ".join(fn.params_src.split())
        sig = f"View.{name}{generics}({params_clean}) -> {fn.return_type}"
        mod_entry: dict[str, Any] = {"signature": sig, "source": fn.source, "params": fn.params[1:]}
        if fn.doc:
            mod_entry["doc"] = fn.doc
        modifiers[name] = mod_entry

    def describe(owner, name, *, static=False):
        fn = fns_by_key[(owner, name)]
        if fn.vis != "pub":
            symbol = f"{owner}.{name}" if owner else name
            raise ValueError(f"Helper {symbol} must be public")
        return {
            "source": fn.source, "params": fn.params[1:] if owner and not static else fn.params,
            "returns": fn.return_type, "doc": fn.doc,
        }

    motion_helpers = {}
    for owner, names in {
        "Frame": ("begin_button", "control_target", "hover_progress", "press_progress", "changing_label", "animated_label_width",
                  "animate_rect_since", "page_transition", "begin_passive", "end_passive", "request_animation_frame",
                  "playback_glyph", "symbol", "morph"),
        "ButtonFeedback": ("finish",),
        "Scene": ("fade_from", "clip_rounded_from", "cache_background"),
    }.items():
        for name in names:
            motion_helpers[f"{owner}.{name}"] = describe(owner, name)

    type_helpers = {"FontFamily.weight": describe("FontFamily", "weight"),
                    "Frame.label": describe("Frame", "label"), "contrast_ink": describe(None, "contrast_ink")}
    art = {f"Frame.{name}": describe("Frame", name) for name in
           ("artwork", "image", "rotated_image", "pixels", "linear_gradient", "radial_gradient")}
    art["Raster.new"] = describe("Raster", "new", static=True)
    art["Raster.push"] = describe("Raster", "push")

    def model_methods(*owners):
        methods = {}
        for fn in all_fns:
            if fn.vis != "pub" or fn.owner not in owners:
                continue
            # Drop only the receiver, including parameterized receivers such as Menu<T>.
            receiver = fn.params and fn.params[0]["type"].split("<", 1)[0] == fn.owner
            methods[f"{fn.owner}.{fn.name}"] = describe(fn.owner, fn.name, static=not receiver)
        return methods

    elements = {
        "roots": {f"Frame.{name}": describe("Frame", name) for name in
                  ("show", "show_actions", "place", "place_actions", "fit_actions", "transition_from",
                   "popover_actions", "hover_card_actions", "sheet_actions", "dialog_actions", "context_menu", "toasts")},
        "constructors": {**{name: describe(None, name) for name in element_ctors},
                         **{f"{fn.owner}.{fn.name}": describe(fn.owner, fn.name) for fn in all_fns
                            if fn.vis == "pub" and fn.owner in ("Frame", "ImageZoom") and fn.return_type == "El"}},
        "commands": model_methods("Menu", "MenuBar", "ToastStack", "HoverCard", "Sheet", "DialogStyle"),
        "editors": {**model_methods("Field", "Picker", "Wheel", "NumberField", "NumberPadHold", "SliderRange",
                                    "ColorPicker", "Calendar", "DateTimeField", "ShortcutRecorder"),
                    "Document.find": describe("Document", "find")},
        "collections": model_methods("Table", "Tree", "TabStrip", "Sortable", "SwipeRows"),
        "navigation": model_methods("Navigation", "AppBar", "SplitPane"),
        "values": model_methods("Keystroke", "DateTimeFormat", "DateRange", "CivilDate", "ClockTime", "Hsva"),
        "modifiers": {fn.name: describe("El", fn.name) for fn in all_fns
                      if fn.vis == "pub" and fn.owner == "El"},
    }
    undocumented = [
        f"{group}.{name} in {entry['source']}"
        for group, entries in elements.items()
        for name, entry in entries.items()
        if not entry["doc"].strip()
    ]
    if undocumented:
        raise ValueError("Missing element documentation for " + "\n".join(undocumented))
    preview = next((entry for entry in recipe_entries if entry.get("symbol") == "CardPreview.view"), None)
    if not preview or "visual_button" not in preview["controls"]:
        raise ValueError("Missing typed element preview recipe for CardPreview.view")
    drawer = next((entry for entry in recipe_entries if entry.get("symbol") == "print_row"), None)
    if not drawer:
        raise ValueError("Missing named disclosure recipe for print_row")
    elements["modifiers"]["shown"]["recipe"] = drawer
    elements["modifiers"]["scroll"]["queries"] = {
        "Frame.scroll_info": describe("Frame", "scroll_info"), "ScrollInfo.limit": describe("ScrollInfo", "limit")
    }
    elements["modifiers"]["selectable"]["queries"] = {
        "Frame.selected_text": describe("Frame", "selected_text")
    }
    return {
        "schema": SCHEMA_VERSION,
        "artwork": {"helpers": art, "assets": "assets/atlas/README.md",
                    "crop": defaults("premium", "Crop")},
        "elements": {**elements, "recipe": "desk/main.blood", "preview": preview},
        "typography": {"helpers": type_helpers},
        "package": pkg_name,
        "version": version,
        "toolchain": toolchain,
        "runtime_sha256": digest,
        "defaults": {
            "presence": defaults("element", "Presence"),
            "scroll": defaults("element_scroll", "Scroll"),
            "style": style_defaults,
            "text_style": text_style_defaults,
            "text_mark": defaults("text_selection", "TextMark"),
            "toast_style": defaults("toasts", "ToastStyle"),
            "icon_style": defaults("icons", "IconStyle"),
            "menu_item": defaults("menu", "MenuItem"),
            "number_options": defaults("number_field", "NumberOptions"),
            "number_pad": defaults("number_field", "NumberPad"),
            "slider_range": defaults("range_slider", "SliderRange"),
            "date_time_format": defaults("date_time", "DateTimeFormat"),
            "date_labels": defaults("date_labels", "DateLabels"),
            "popover_style": defaults("overlay", "PopoverStyle"),
            "dialog_style": defaults("overlay", "DialogStyle"),
            "form_field": {k: v for k, (_, v) in form_field_struct.items()},
            "theme": {
                "palettes": palettes,
                "literal": literal_metrics,
                "desktop": {**literal_metrics, **desktop_metrics},
                "comfortable": density("comfortable"),
                "compact": density("compact"),
                "color_roles": color_roles,
            },
        },
        "enums": enums,
        "icons": {
            "constructors": icon_ctors,
            "builtins": builtin_icons,
            "constraints": [
                f"SVG path up to {validators['max_icon_path_bytes']} bytes with valid segments",
                "Positive finite view_box",
                "Finite stroke >= 0.0",
                "fill == true or stroke > 0.0",
                "Finite size >= 0.0 (0 uses theme.size + 4.0)",
                f"abs(offset_x) <= {validators['icon_offset_abs_max']} and abs(offset_y) <= {validators['icon_offset_abs_max']}",
                "IconColor.Custom alpha byte must be nonzero",
            ],
        },
        "modifiers": modifiers,
        "motion": {
            "defaults": motion_defaults,
            "helpers": motion_helpers,
            "button_scale": {"props": ["style.hover_scale", "style.press_scale"],
                             "automatic": style_defaults["press_scale"],
                             "stock_press": float(stock_scale.group(1)),
                             "widget_press": defaults("widgets", "WidgetStyle")["press_scale"],
                             "affects_layout": False, "affects_hit_bounds": False},
            "playback": {"icons": ["play", "pause"], "keep_key": True, "curve": motion_defaults["playback"]},
            "transitions": validators["transitions"],
            "toggle": {"slot": validators["toggle_slot"], "curve": motion_defaults["toggle"],
                       "stock_curve": validators["toggle_stock"]},
            "segmented": {
                "slot": validators["segmented_slot"],
                **validators["segmented_curve"],
            },
            "layout_reflow": {
                "prop": "style.animate_layout",
                "slot": validators["layout_slot"],
                **validators["layout_curve"],
            },
            "reveal": {
                "slot": validators["reveal_slot"],
                "enter_ms": motion_defaults["enter_ms"],
                "exit_ms": motion_defaults["exit_ms"],
                "slide_max_dip": validators["reveal_slide_max"],
                "input_on_exit": False,
            },
            "custom_property_id_min": 1000,
            "reduced_motion": "Settles immediately and clears pending wake deadlines",
        },
        "actions": {
            "bind_with": "View.on(message)",
            "typed_mount": {
                "signature": "Frame.mount_actions<T>(root, theme)",
                "required_kinds": validators["required_actions"],
                "validation": "Every supplied message must decode as T. Frame.mount accepts unbound controls.",
            },
            "read_with": [
                "Frame.action<T>(event)",
                "Frame.change<T>(event)",
                "Frame.slider_change(key, event, value)",
                "Field.handle(event, frame, out)",
                "Picker.handle(event, frame, out)",
            ],
            "allowed_kinds": list(validators["action_bindable_kinds"]),
            "payloads": {
                kind: _action_payload(kind, validators)["payload"]
                for kind in validators["action_bindable_kinds"]
            },
        },
        "limits": {
            "view": {
                "max_depth": validators["max_depth"],
                "max_app_key": validators["max_app_key"],
                "max_open_pickers": validators["max_open_pickers"],
                "max_icon_path_bytes": validators["max_icon_path_bytes"],
                "icon_offset_abs_max": validators["icon_offset_abs_max"],
                "slider_min_width_dip": validators["slider_min_width"],
                "slider_min_height_dip": validators["slider_min_height"],
                "max_gradient_stops": validators["max_gradient_stops"],
                "label_measure_passes": validators["label_measure_passes"],
                "unique_sibling_names": True,
                "unique_explicit_ids": True,
                "no_nul_in_strings": True,
            },
            "motion": {
                "refresh_hz_min": validators["refresh_hz_min"],
                "refresh_hz_max": validators["refresh_hz_max"],
                "refresh_hz_fallback": validators["refresh_hz_fallback"],
                "spring_seconds_min": validators["spring_seconds_min"],
                "spring_seconds_max": validators["spring_seconds_max"],
                "spring_bounce_open_interval": [
                    validators["spring_bounce_min"],
                    validators["spring_bounce_max"],
                ],
            },
            "edits": {
                "schema": validators["edit_schema"],
                "max_batch_edits": validators["max_batch_edits"],
                "max_tree_nodes": validators["max_tree_nodes"],
                "max_tree_depth": validators["max_tree_depth"],
                "max_id_bytes": validators["max_id_bytes"],
                "max_label_bytes": validators["max_label_bytes"],
                "max_spacing_dips": validators["max_spacing_dips"],
                "max_button_choices": validators["max_button_choices"],
                "operations": validators["edit_operations"],
                "editable_groups": validators["editable_groups"],
            },
            "platform": {
                "single_ui_thread": True,
                "pure_view_and_event": True,
                "custom_caption_hosts": ["windows"],
                "instant_and_adaptive_hosts": ["windows"],
                "reduced_motion_hosts": ["windows", "macos", "linux"],
                "ffi_capabilities_required": ["allow_ffi", ".Fs"],
            },
        },
        "recipes": recipe_entries,
        "controls": controls,
    }


def render(catalog_data: Mapping[str, Any]) -> bytes:
    """Serialize catalog_data deterministically with LF line endings."""
    return (json.dumps(catalog_data, indent=2) + "\n").encode("utf-8")


def build_bytes(
    version: str,
    tar_bytes: bytes,
    recipes: Mapping[str, bytes],
    *,
    workspace: bytes | None = None,
) -> bytes:
    return render(build(version, tar_bytes, recipes, workspace=workspace))


def verify_starter(work: Path, version: str, tar_bytes: bytes) -> dict[str, Any]:
    """Verify components.json, its digest binding to tar_bytes and salty.lock, and recipes."""
    catalog_path = work / "components.json"
    if not catalog_path.is_file():
        raise ValueError("Starter is missing components.json")
    raw = catalog_path.read_bytes()
    if b"\r\n" in raw:
        raise ValueError("components.json must use LF line endings")
    doc = json.loads(raw.decode("utf-8"))
    if doc.get("schema") != SCHEMA_VERSION:
        raise ValueError(f"Unexpected components.json schema: {doc.get('schema')}")
    if doc.get("version") != version:
        raise ValueError(f"components.json version {doc.get('version')} != {version}")
    expected_digest = sha256(tar_bytes).hexdigest()
    if doc.get("runtime_sha256") != expected_digest:
        raise ValueError("components.json runtime_sha256 does not match the runtime archive")

    lock_path = work / "salty.lock"
    if not lock_path.is_file():
        raise ValueError("Starter is missing salty.lock")
    lock_parts = lock_path.read_text(encoding="utf-8").strip().split()
    if len(lock_parts) != 2 or lock_parts[0] != version or lock_parts[1] != doc["runtime_sha256"]:
        raise ValueError("components.json digest does not match salty.lock")

    recipe_files: dict[str, bytes] = {}
    for rel in ("desk/main.blood", "desk/recipes.blood"):
        file_path = work / rel
        if not file_path.is_file():
            raise ValueError(f"Starter is missing recipe file {rel}")
        recipe_files[rel] = file_path.read_bytes()

    workspace_path = work / "workspace.blood"
    if not workspace_path.is_file():
        raise ValueError("Starter is missing workspace.blood")
    workspace_bytes = workspace_path.read_bytes()
    expected_bytes = build_bytes(version, tar_bytes, recipe_files, workspace=workspace_bytes)
    if raw != expected_bytes:
        raise ValueError("components.json does not match the shipped runtime and recipes")

    for control in doc["controls"]:
        pointer = control.get("recipe")
        if not isinstance(pointer, dict) or "file" not in pointer or "line" not in pointer:
            raise ValueError(f"Control '{control.get('name')}' has malformed recipe pointer")
        target = work / pointer["file"]
        if not target.is_file():
            raise ValueError(f"Recipe pointer target missing: {pointer['file']}")
        lines = _normalize_text(target.read_bytes()).split("\n")
        if not (1 <= pointer["line"] <= len(lines)):
            raise ValueError(f"Recipe pointer line out of range for {control['name']}")
        if f"salty.View.{control['name']}" not in lines[pointer["line"] - 1]:
            raise ValueError(
                f"Recipe pointer {pointer['file']}:{pointer['line']} does not match salty.View.{control['name']}"
            )
    return doc
