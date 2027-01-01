"""Unit tests for tools/release/catalog.py, starter packaging, and stale recipes."""
from __future__ import annotations

from hashlib import sha256
import io
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[2]
RELEASE_DIR = REPO_ROOT / "tools" / "release"
if str(RELEASE_DIR) not in sys.path:
    sys.path.insert(0, str(RELEASE_DIR))

import catalog
import package
import recipes as recipe_search
import verify


def _shipped_inputs() -> tuple[str, dict[str, bytes], bytes, dict[str, bytes], bytes]:
    files = package.local_files(REPO_ROOT)
    match = re.search(r'version: "([^"]+)"', files["package.blood"].decode("utf-8"))
    if match is None:
        raise AssertionError("package.blood is missing version")
    version = "v" + match.group(1)
    tar = package.runtime(files)
    recipes = {
        "desk/main.blood": package.source_bytes(package.TEMPLATES / "starter.blood.in"),
        "desk/recipes.blood": package.source_bytes(package.TEMPLATES / "recipes.blood.in"),
    }
    workspace = package.source_bytes(package.TEMPLATES / "workspace.blood.in")
    return version, files, tar, recipes, workspace


class CatalogGenerationTests(unittest.TestCase):
    def test_workspace_and_generated_clients_use_the_locked_compiler(self) -> None:
        blood = json.loads((REPO_ROOT / "upstream.lock.json").read_text(encoding="utf-8"))["blood"]
        for path in ("workspace.blood", "tests/consumer/workspace.blood.in",
                     "tests/toolchain/package.blood.in", "web/package.blood.in", "mobile/build.mjs",
                     "tools/comparison/rune/compare.py", "tools/comparison/animation/bloodui.py"):
            with self.subTest(path=path):
                source = (REPO_ROOT / path).read_text(encoding="utf-8")
                self.assertEqual(re.findall(r'toolchain:\s*"([^"]+)"', source), [blood["version"]])
        installer = (REPO_ROOT / "tools/toolchain/install.ps1").read_text(encoding="utf-8")
        self.assertIn(f"$version = '{blood['version']}'", installer)
        self.assertIn(f"$archiveDigest = '{blood['windows_sha256']}'", installer)

    def test_element_contracts_and_preview_are_bound_to_packaged_sources(self) -> None:
        version, files, tar, recipes, workspace = _shipped_inputs()
        doc = catalog.build(version, tar, recipes, workspace=workspace)
        elements = doc["elements"]
        for group in ("roots", "constructors", "modifiers"):
            for name, item in elements[group].items():
                with self.subTest(group=group, name=name):
                    self.assertTrue(item["doc"].strip())
                    self.assertIn(item["source"], files)
        self.assertIn("nonblank", elements["modifiers"]["on_press"]["doc"])
        self.assertIn("reduced motion", elements["modifiers"]["motion"]["doc"])
        for modifier in ("aspect_ratio", "fit_font", "w_fraction", "scrim", "group_color", "matched"):
            self.assertIn(modifier, elements["modifiers"])
        self.assertIn("guarded", elements["modifiers"])
        self.assertEqual([p["name"] for p in elements["modifiers"]["expanded"]["params"]], ["open"])
        scroll = elements["modifiers"]["scroll"]
        self.assertIn(".RevealRow(", scroll["doc"])
        self.assertEqual([p["name"] for p in scroll["params"]], ["options"])
        self.assertEqual(scroll["queries"]["Frame.scroll_info"]["returns"], "Option<ScrollInfo>")
        self.assertEqual(scroll["queries"]["ScrollInfo.limit"]["returns"], "f32")
        self.assertEqual(doc["defaults"]["scroll"], {
            "anchor": True, "follow_end": False, "reveal": "", "min_thumb": 22.0,
            "device_pixels": 0.0, "maintain_visible_content_position": "None",
        })
        shown = elements["modifiers"]["shown"]
        self.assertEqual([p["name"] for p in shown["params"]], ["open", "style"])
        self.assertEqual(doc["defaults"]["presence"], {
            "x": 0.0, "y": 0.0, "enter": "Settle", "exit": "Snap", "fade": True,
            "fade_after": 0.0, "timed": False, "restore": "", "restore_id": ""
        })
        drawer = shown["recipe"]
        self.assertIn(drawer, doc["recipes"])
        self.assertEqual(drawer["symbol"], "print_row")
        self.assertIn("button", drawer["elements"])
        self.assertIn(".shown(open,", recipes[drawer["file"]].decode())
        self.assertIn(".expanded(open)", recipes[drawer["file"]].decode())
        self.assertIn(elements["recipe"], recipes)
        preview = elements["preview"]
        self.assertIn(preview, doc["recipes"])
        self.assertIn("visual_button", preview["controls"])
        self.assertEqual(preview["command"], "blood test")
        swipe = list(recipe_search.filtered_recipes(doc["recipes"], "InboxRecipe.view button"))
        self.assertEqual([item["test"] for item in swipe], [
            "an interrupted closing swipe restores the Pin button without invoking it",
            "a closed swipe row offers the same Pin command by keyboard",
        ])
        transfer = next(item for item in doc["recipes"] if "transfer feedback" in item["test"])
        self.assertEqual(transfer.get("symbol"), "TransferRecipe.view")
        controls = {"badge", "progress", "progress_circle", "loader", "spinner", "skeleton",
                    "callout", "description_list", "accordion", "accordion_item"}
        self.assertLessEqual(controls, set(transfer["elements"]))
        self.assertNotIn("accordion_item", preview["elements"])
        self.assertEqual(doc["enums"]["LoaderMode"], ["Normal", "Paused", "Essential", "EssentialPaused"])
        self.assertLessEqual({"ProgressBar", "Note", "DescriptionList", "Term", "Definition"},
                             set(doc["enums"]["AccessibleRole"]))
        source = recipes[preview["file"]].decode()
        self.assertIn(f'test "{preview["test"]}"', source)
        self.assertIn(f'impl salty.Application for {preview["symbol"].split(".")[0]}', source)

        for targets in ((b"el",), (b"El.on_press",), (b"el", b"El.on_press")):
            mutated = dict(files)
            path = "src/element.blood"
            for target in targets:
                mutated[path] = mutated[path].replace(b"pub fn " + target + b"(", b"\npub fn " + target + b"(", 1)
            with self.assertRaisesRegex(ValueError, "Missing element documentation") as missing:
                catalog.build(version, package.runtime(mutated), recipes, workspace=workspace)
            for target in targets:
                expected = "constructors.el" if target == b"el" else "modifiers.on_press"
                self.assertIn(f"{expected} in src/element.blood", str(missing.exception))

    def test_another_draw_cannot_claim_an_unused_application(self) -> None:
        version, _files, tar, recipes, workspace = _shipped_inputs()
        path = "desk/recipes.blood"
        source, count = re.subn(
            rb"let app = TransferRecipe \{[^}]*\}",
            b'let unused = TransferRecipe {}\n        let app = CardPreview {}',
            recipes[path],
        )
        self.assertEqual(count, 1)
        with self.assertRaisesRegex(ValueError, "Application 'TransferRecipe'.*not exercised"):
            catalog.build(version, tar, {**recipes, path: source}, workspace=workspace)

    def test_catalog_covers_all_shipped_view_constructors_and_builtin_icons_without_exclusions(self) -> None:
        version, _files, tar, recipes, workspace = _shipped_inputs()
        doc = catalog.build(version, tar, recipes, workspace=workspace)

        expected_views: set[str] = set()
        expected_builtins: set[str] = set()
        for path in sorted((REPO_ROOT / "src").glob("*.blood")):
            text = package.source_bytes(path).decode("utf-8")
            for match in re.finditer(
                r"^pub\s+fn\s+View\.([A-Za-z_][A-Za-z0-9_]*)(?:<[^>]*>)?\s*\(([^)]*)\)\s*->\s*View\b",
                text,
                re.MULTILINE,
            ):
                params = match.group(2)
                if not re.match(r"^\s*(?:move\s+|mut\s+)*[A-Za-z_][A-Za-z0-9_]*\s*:\s*View\b", params):
                    expected_views.add(match.group(1))
            for name in re.findall(
                r"^pub\s+fn\s+Icon\.([A-Za-z_][A-Za-z0-9_]*)\(\s*\)\s*->\s*Icon\b",
                text,
                re.MULTILINE,
            ):
                expected_builtins.add(name)

        self.assertEqual(doc["schema"], catalog.SCHEMA_VERSION)
        self.assertEqual(doc["package"], "salty")
        self.assertEqual(doc["version"], version)
        self.assertEqual(doc["toolchain"], "0.0.27")
        self.assertEqual(doc["runtime_sha256"], sha256(tar).hexdigest())

        control_names = [item["name"] for item in doc["controls"]]
        self.assertEqual(control_names, sorted(expected_views))
        self.assertEqual(len(control_names), 31)
        self.assertIn("segmented", control_names)
        self.assertIn("form_field", control_names)
        self.assertEqual(doc["icons"]["builtins"], sorted(expected_builtins))
        self.assertEqual(set(doc["elements"]["roots"]),
                         {"Frame.show", "Frame.show_actions", "Frame.place", "Frame.place_actions",
                          "Frame.fit_actions", "Frame.transition_from", "Frame.popover_actions", "Frame.dialog_actions",
                          "Frame.hover_card_actions", "Frame.sheet_actions", "Frame.context_menu", "Frame.toasts"})
        self.assertEqual(doc["elements"]["roots"]["Frame.context_menu"]["params"][0]["name"], "trigger")
        self.assertEqual(doc["elements"]["commands"]["Sheet.handle"]["returns"], "bool")
        self.assertEqual(doc["elements"]["commands"]["DialogStyle.handle"]["returns"], "bool")
        self.assertEqual(doc["elements"]["commands"]["HoverCard.new"]["params"][0]["name"], "timer")
        queries = doc["elements"]["modifiers"]["selectable"]["queries"]
        self.assertEqual(queries["Frame.selected_text"]["returns"], "Option<str>")
        self.assertEqual(doc["elements"]["commands"]["ToastStack.new"]["params"][0]["name"], "timer")
        self.assertEqual(doc["elements"]["commands"]["ToastStack.handle"]["returns"], "ToastReply<T>")
        self.assertEqual(doc["elements"]["collections"]["TabStrip.handle"]["returns"], "TabReply")
        navigation = doc["elements"]["navigation"]
        self.assertEqual(navigation["Navigation.page"]["returns"], "El")
        self.assertEqual(navigation["AppBar.scroll"]["params"][0]["name"], "offset")
        self.assertEqual(navigation["SplitPane.element"]["params"][0]["name"], "name")
        self.assertEqual(doc["defaults"]["number_pad"]["disabled_digits"], 0)
        editors = doc["elements"]["editors"]
        self.assertEqual(editors["ShortcutRecorder.handle"]["returns"], "ShortcutReply")
        self.assertEqual(editors["NumberPadHold.handle"]["returns"], "bool")
        self.assertEqual(editors["Wheel.handle"]["returns"], "PickerReply")
        self.assertEqual(editors["Wheel.handle_date"]["returns"], "DateTimeReply")
        self.assertEqual(editors["Document.find"]["params"][0]["name"], "query")
        self.assertEqual(doc["elements"]["values"]["Keystroke.keycaps"]["returns"], "Vec<str>")
        self.assertEqual(doc["defaults"]["toast_style"]["timeout_ms"], 4000)
        self.assertEqual(doc["defaults"]["text_mark"]["underline"], 0)
        action_root = doc["elements"]["roots"]["Frame.show_actions"]
        self.assertEqual(action_root["returns"], "bool")
        self.assertEqual([p["name"] for p in action_root["params"]], ["root", "theme"])
        for name, params in (("named", ["name"]), ("press", ["label", "message"]), ("icon_rotation", ["radians"]),
                             ("marks", ["marks"]), ("selectable", ["enabled"]), ("keep_selection", [])):
            modifier = doc["elements"]["modifiers"][name]
            self.assertEqual(modifier["returns"], "El")
            self.assertEqual([p["name"] for p in modifier["params"]], params)
        for name in ("col", "row", "control", "symbol", "image", "text", "page", "button", "toggle", "checkbox",
                     "field", "picker", "slider", "segmented", "radio_group", "grid", "toolbar", "paragraph",
                     "keycaps", "shortcut_recorder", "link", "number_pad", "Frame.wheel_picker", "status",
                     "range_slider", "number_field", "color_picker", "calendar", "Frame.date_time_field", "Frame.date_time_wheel",
                     "Frame.table", "Frame.tree", "Frame.tab_strip", "callout", "description_list", "master_detail",
                     "accordion", "accordion_item", "progress", "progress_circle", "loader", "spinner", "skeleton",
                     "ImageZoom.controls"):
            self.assertEqual(doc["elements"]["constructors"][name]["returns"], "El")
        zoom = doc["elements"]["constructors"]["ImageZoom.controls"]
        self.assertEqual([p["name"] for p in zoom["params"]], ["out", "fit", "into", "close", "theme", "labels"])
        self.assertEqual([p["name"] for p in doc["elements"]["modifiers"]["on_press"]["params"]], ["id", "label"])
        self.assertEqual(
            [item["name"] for item in doc["icons"]["constructors"]],
            ["filled", "new", "outline"],
        )

        for item in doc["controls"]:
            with self.subTest(control=item["name"]):
                self.assertTrue(item["props"])
                self.assertEqual(item["props"][0]["name"], "name")
                self.assertTrue(item["props"][0]["required"])
                self.assertIn("mode", item["children"])
                self.assertIn("bindable", item["actions"])
                self.assertTrue(item["motion"])
                self.assertTrue(item["constraints"])
                pointer = item["recipe"]
                self.assertIn(pointer["file"], recipes)
                self.assertGreaterEqual(pointer["line"], 1)
                self.assertTrue(pointer["test"])
                lines = recipes[pointer["file"]].decode("utf-8").split("\n")
                self.assertIn(f"salty.View.{item['name']}", lines[pointer["line"] - 1])

    def test_catalog_matches_shipped_validators_defaults_and_motion(self) -> None:
        version, _files, tar, recipes, workspace = _shipped_inputs()
        doc = catalog.build(version, tar, recipes, workspace=workspace)

        self.assertEqual(doc["defaults"]["style"]["intent"], "Primary")
        self.assertEqual(doc["defaults"]["style"]["length"], -1.0)
        self.assertEqual(doc["defaults"]["text_style"]["overflow"], "Ellipsis")
        self.assertEqual(doc["defaults"]["icon_style"]["stroke"], 1.7)
        self.assertEqual(doc["defaults"]["icon_style"]["view_box"], {"x": 0.0, "y": 0.0, "w": 24.0, "h": 24.0})
        self.assertEqual(doc["defaults"]["form_field"], {"help": "", "error": "", "required": False, "description": "", "prefix": ""})
        self.assertEqual(doc["defaults"]["theme"]["palettes"], ["light", "dark"])
        self.assertEqual(doc["defaults"]["theme"]["comfortable"]["height"], 36.0)
        self.assertEqual(doc["defaults"]["theme"]["compact"]["height"], 24.0)
        self.assertEqual(doc["defaults"]["theme"]["desktop"]["button_weight"], 500)
        self.assertEqual(doc["defaults"]["theme"]["desktop"]["height"], 28.0)
        self.assertEqual(doc["defaults"]["theme"]["desktop"]["caption"], 11)
        self.assertEqual(doc["defaults"]["theme"]["literal"]["caption"], 12)
        self.assertNotIn("caption", doc["defaults"]["theme"]["comfortable"])
        self.assertEqual(doc["defaults"]["menu_item"], {
            "shortcut": "", "disabled": False, "checked": "None", "radio": False, "access_key": ""})
        editors = doc["elements"]["editors"]
        self.assertEqual(editors["Field.multiline"]["returns"], "Field")
        self.assertEqual(editors["Field.multiline"]["params"][0]["name"], "key")
        self.assertEqual(editors["Picker.select_many"]["params"][0]["name"], "ids")
        self.assertEqual(editors["Picker.selected_ids"]["returns"], "Vec<u64>")
        self.assertEqual(editors["NumberField.new"]["params"][0]["name"], "key")
        self.assertEqual(editors["NumberField.value"]["params"], [])
        self.assertEqual(editors["SliderRange.handle"]["params"][0]["name"], "e")
        self.assertEqual(editors["ColorPicker.handle"]["returns"], "ColorReply")
        self.assertEqual(editors["Calendar.preview"]["returns"], "Option<DateRange>")
        self.assertEqual(editors["DateTimeField.value"]["returns"], "DateTimeValue")
        self.assertEqual(doc["elements"]["values"]["CivilDate.new"]["params"][0]["name"], "year")
        self.assertEqual(doc["elements"]["values"]["Hsva.from_hex"]["params"][0]["name"], "text")
        self.assertEqual(doc["elements"]["collections"]["Tree.add"]["params"][0]["name"], "id")
        self.assertEqual(doc["elements"]["collections"]["Table.handle"]["returns"], "RowReply")
        self.assertEqual(doc["elements"]["collections"]["Sortable.handle"]["returns"], "SortReply")
        self.assertEqual(doc["elements"]["collections"]["SwipeRows.handle"]["returns"], "SwipeReply")
        self.assertEqual(doc["enums"]["DateTimeKind"], ["Date", "Time", "Both"])
        self.assertEqual(doc["defaults"]["number_options"]["step"], 1.0)
        self.assertEqual(doc["defaults"]["date_time_format"]["order"], "YearFirst")
        self.assertEqual(doc["defaults"]["date_labels"]["month_title"], "")
        self.assertEqual(doc["defaults"]["slider_range"]["gap"], 0.0)
        self.assertEqual(doc["defaults"]["popover_style"]["side"], "Below")
        self.assertEqual(doc["defaults"]["dialog_style"]["placement"], "Center")
        self.assertEqual(doc["enums"]["DialogPlacement"], ["Center", "Left", "Right"])
        self.assertEqual(doc["enums"]["MenuReply"], ["Ignored", "Consumed", "Changed", "Run { action: T }"])
        self.assertNotIn("button_weight", doc["defaults"]["theme"]["color_roles"])
        self.assertEqual(doc["elements"]["constructors"]["Frame.virtual_rows"]["returns"], "El")
        self.assertEqual(doc["elements"]["constructors"]["menu"]["returns"], "El")
        self.assertEqual(doc["elements"]["commands"]["Menu.handle"]["returns"], "MenuReply<T>")
        self.assertEqual(doc["elements"]["commands"]["MenuBar.handle"]["returns"], "MenuReply<T>")
        self.assertIn("menu_bar", doc["elements"]["constructors"])

        self.assertEqual(doc["motion"]["defaults"]["enter_ms"], 160)
        self.assertEqual(doc["defaults"]["text_style"]["line_height"], 0.0)
        self.assertIn("FontFamily", doc["enums"])
        self.assertEqual(doc["artwork"]["crop"], {"x": 0.5, "y": 0.5, "zoom": 1.0, "radius": 0.0})
        self.assertEqual(len(doc["artwork"]["helpers"]["Raster.new"]["params"]), 2)
        self.assertEqual(set(doc["typography"]["helpers"]), {"Frame.label", "FontFamily.weight", "contrast_ink"})
        for name in ("Frame.changing_label", "Frame.symbol", "Frame.begin_button", "ButtonFeedback.finish"):
            self.assertIn(name, doc["motion"]["helpers"])
        self.assertEqual(doc["motion"]["defaults"]["exit_ms"], 110)
        self.assertEqual(doc["defaults"]["style"]["hover_scale"], 1.0)
        self.assertEqual(doc["defaults"]["style"]["press_scale"], -1.0)
        self.assertEqual(doc["motion"]["button_scale"]["automatic"], -1.0)
        self.assertEqual(doc["motion"]["button_scale"]["stock_press"], 1.0)
        self.assertEqual(doc["motion"]["button_scale"]["widget_press"], 0.965)
        self.assertFalse(doc["motion"]["button_scale"]["affects_hit_bounds"])
        helpers = doc["motion"]["helpers"]
        target = helpers["Frame.control_target"]
        self.assertEqual([p["name"] for p in target["params"] if p["required"]], ["key", "bounds", "label"])
        self.assertEqual(target["params"][3]["default"], "Button")
        self.assertEqual(target["returns"], "bool")
        self.assertEqual(helpers["Frame.page_transition"]["returns"], "PagePose")
        self.assertEqual(helpers["Frame.animated_label_width"]["params"][0]["name"], "key")
        self.assertIn("Scene.clip_rounded_from", helpers)
        self.assertEqual(
            doc["motion"]["defaults"]["toggle"],
            {"curve": "Spring", "seconds": 0.24, "bounce": 0.1},
        )
        self.assertEqual(list(doc["motion"]["transitions"].keys()), ["Selection", "Feedback", "Disclosure", "Pulse"])
        self.assertEqual(doc["motion"]["transitions"]["Selection"]["slot"], 610)
        self.assertEqual(doc["motion"]["transitions"]["Feedback"]["slot"], 611)
        self.assertEqual(doc["motion"]["transitions"]["Disclosure"]["slot"], 612)
        self.assertEqual(doc["motion"]["transitions"]["Pulse"]["slot"], 614)
        self.assertEqual(doc["motion"]["reveal"]["slot"], 613)
        self.assertEqual(doc["motion"]["toggle"]["slot"], 306)
        self.assertEqual(doc["motion"]["toggle"]["curve"], doc["motion"]["defaults"]["toggle"])
        self.assertEqual(doc["motion"]["toggle"]["stock_curve"], {"curve": "Spring", "seconds": 0.25, "bounce": 0.0})
        self.assertEqual(doc["motion"]["segmented"]["slot"], 316)
        self.assertEqual(doc["motion"]["segmented"]["default_key"], "tabs")
        self.assertEqual(doc["motion"]["segmented"]["seconds"], 0.18)
        self.assertEqual(doc["motion"]["segmented"]["easing"], "EaseInOut")
        self.assertIn("Finite stroke >= 0.0", doc["icons"]["constraints"])
        self.assertIn("fill == true or stroke > 0.0", doc["icons"]["constraints"])
        mount = doc["actions"]["typed_mount"]
        self.assertIn("Frame.mount_actions<T>", mount["signature"])
        self.assertCountEqual(mount["required_kinds"], ["Button", "VisualButton", "Icon", "Checkbox", "Switch", "Slider", "Radio"])
        self.assertEqual(doc["motion"]["layout_reflow"]["slot"], 314)

        self.assertEqual(doc["limits"]["view"]["max_depth"], 96)
        self.assertEqual(doc["limits"]["view"]["max_app_key"], 0x7FFFFFFFFFFFFFFF)
        self.assertEqual(doc["limits"]["view"]["max_open_pickers"], 1)
        self.assertEqual(doc["limits"]["view"]["max_icon_path_bytes"], 65536)
        self.assertEqual(doc["limits"]["view"]["icon_offset_abs_max"], 0.5)
        self.assertEqual(doc["limits"]["view"]["slider_min_width_dip"], 16.0)
        self.assertEqual(doc["limits"]["view"]["slider_min_height_dip"], 16.0)
        self.assertEqual(doc["limits"]["view"]["max_gradient_stops"], 32)
        self.assertEqual(doc["limits"]["view"]["label_measure_passes"], 8)

        self.assertEqual(doc["limits"]["motion"]["refresh_hz_min"], 15)
        self.assertEqual(doc["limits"]["motion"]["refresh_hz_max"], 1000)
        self.assertEqual(doc["limits"]["motion"]["refresh_hz_fallback"], 60)
        self.assertEqual(doc["limits"]["motion"]["spring_seconds_min"], 0.000001)
        self.assertEqual(doc["limits"]["motion"]["spring_seconds_max"], 10000.0)
        self.assertEqual(doc["limits"]["motion"]["spring_bounce_open_interval"], [-1.0, 1.0])

        self.assertEqual(doc["limits"]["edits"]["schema"], 1)
        self.assertEqual(doc["limits"]["edits"]["max_batch_edits"], 32)
        self.assertEqual(doc["limits"]["edits"]["max_tree_nodes"], 512)
        self.assertEqual(doc["limits"]["edits"]["max_tree_depth"], 24)
        self.assertEqual(doc["limits"]["edits"]["max_id_bytes"], 96)
        self.assertEqual(doc["limits"]["edits"]["max_label_bytes"], 256)
        self.assertEqual(doc["limits"]["edits"]["max_spacing_dips"], 64)
        self.assertEqual(doc["limits"]["edits"]["max_button_choices"], 64)
        self.assertEqual(doc["limits"]["edits"]["operations"],
                         ["Spacing", "Label", "Move", "Button", "InsertChild", "MoveChild"])
        self.assertEqual(doc["limits"]["edits"]["editable_groups"], ["Column", "Row", "Stack", "Toolbar", "Grid"])

        by_name = {item["name"]: item for item in doc["controls"]}
        self.assertEqual(by_name["actions"]["children"]["allowed_kinds"], ["Button", "VisualButton", "Icon"])
        self.assertEqual(by_name["actions"]["children"]["primary_count"], 1)
        self.assertFalse(by_name["actions"]["actions"]["bindable"])

        self.assertEqual(by_name["segmented"]["kind"], "Row")
        self.assertEqual(by_name["segmented"]["source"], "src/segmented.blood")
        self.assertEqual(
            by_name["segmented"]["props"],
            [
                {"name": "name", "type": "str", "required": True},
                {"name": "items", "type": "Vec<View>", "required": True},
                {"name": "style", "type": "Style", "required": False, "default": {}},
            ],
        )
        self.assertEqual(
            by_name["segmented"]["children"],
            {"mode": "many", "allowed_kinds": ["Button", "Icon"], "selected_count": 1},
        )
        self.assertFalse(by_name["segmented"]["actions"]["bindable"])
        self.assertFalse(by_name["segmented"]["decorative_in_visual_button"])
        self.assertEqual(by_name["segmented"]["motion"], ["feedback", "segmented", "layout_reflow"])
        self.assertEqual(by_name["segmented"]["recipe"]["file"], "desk/recipes.blood")

        self.assertEqual(by_name["form_field"]["kind"], "Stack")
        self.assertEqual(by_name["form_field"]["source"], "src/form_field.blood")
        self.assertEqual(
            by_name["form_field"]["props"],
            [
                {"name": "name", "type": "str", "required": True},
                {"name": "label", "type": "str", "required": True},
                {"name": "control", "type": "View", "required": True},
                {"name": "options", "type": "FormField", "required": False, "default": {}},
                {"name": "style", "type": "Style", "required": False, "default": {}},
            ],
        )
        self.assertEqual(
            by_name["form_field"]["options"],
            [
                {"name": "help", "type": "str", "default": ""},
                {"name": "error", "type": "str", "default": ""},
                {"name": "required", "type": "bool", "default": False},
                {"name": "description", "type": "str", "default": ""},
                {"name": "prefix", "type": "str", "default": ""},
            ],
        )
        self.assertEqual(
            by_name["form_field"]["children"],
            {"mode": "one", "allowed_kinds": ["Field", "Picker", "Slider"], "reserved_names": ["label", "help", "error"]},
        )
        self.assertFalse(by_name["form_field"]["actions"]["bindable"])
        self.assertFalse(by_name["form_field"]["decorative_in_visual_button"])
        self.assertEqual(by_name["form_field"]["motion"], ["layout_reflow"])
        self.assertEqual(by_name["form_field"]["recipe"]["file"], "desk/recipes.blood")

        self.assertIn("f.mount_actions<", recipes["desk/recipes.blood"].decode("utf-8"))
        settings_recipe = next(
            entry for entry in doc["recipes"]
            if entry["file"] == "desk/recipes.blood" and "segmented" in entry["controls"]
        )
        self.assertIn("form_field", settings_recipe["controls"])

        self.assertEqual(by_name["visual_button"]["children"]["mode"], "one")
        self.assertTrue(by_name["visual_button"]["children"]["decorative_only"])
        self.assertEqual(by_name["visual_button"]["actions"], {"bindable": True, "payload": "Change.Press"})

        self.assertEqual(by_name["poster"]["children"]["mode"], "one")
        self.assertTrue(by_name["poster"]["children"]["decorative_only"])
        self.assertFalse(by_name["poster"]["actions"]["bindable"])

        self.assertEqual(by_name["reveal"]["children"]["mode"], "one")
        self.assertIn("reveal", by_name["reveal"]["motion"])
        self.assertNotIn("Disclosure", by_name["reveal"]["motion"])
        self.assertIn("toggle", by_name["switch_control"]["motion"])
        self.assertNotIn("Selection", by_name["switch_control"]["motion"])
        for name in ("button", "visual_button"):
            self.assertNotIn("Pulse", by_name[name]["motion"])
        for name in ("icon_toggle", "icon_label", "icon_action", "button_with_icon", "icon_button"):
            self.assertIn("Pulse", by_name[name]["motion"])
        self.assertFalse(by_name["reveal"]["actions"]["bindable"])

        self.assertEqual(by_name["section"]["children"]["reserved_names"], ["heading"])
        self.assertEqual(by_name["checkbox"]["actions"], {"bindable": True, "payload": "Change.Checked(bool)"})
        self.assertEqual(by_name["icon_toggle"]["actions"]["payload"], "Change.Checked(bool)")
        self.assertEqual(doc["actions"]["payloads"]["Icon"], "Change.Press")
        for name in ("icon_action", "icon_button", "button"):
            self.assertEqual(by_name[name]["actions"]["payload"], "Change.Press")
        self.assertEqual(by_name["switch_control"]["actions"], {"bindable": True, "payload": "Change.Checked(bool)"})
        self.assertEqual(by_name["slider"]["actions"]["payload"], "Change.Range(f32)")
        self.assertEqual(by_name["field"]["actions"]["payload"], "Change.Text(str)")
        self.assertEqual(by_name["picker"]["actions"]["helper"], "Picker.handle")
        self.assertEqual(by_name["heading"]["implicit_style"], {"text.role": "Heading"})
        self.assertEqual(by_name["body"]["implicit_style"], {"text.overflow": "Wrap"})
        self.assertEqual(by_name["caption"]["implicit_style"], {"text.role": "Caption"})
        self.assertEqual(by_name["icon_toggle"]["implicit_style"], {"pulse": True})

        for non_interactive in ("row", "column", "stack", "grid", "toolbar", "space", "text", "glyph", "artwork", "badge"):
            self.assertFalse(by_name[non_interactive]["actions"]["bindable"])

        self.assertEqual(set(doc["modifiers"].keys()), {"identified", "issue", "on", "valid", "reflow"})

    def test_shared_view_factories_resolve_only_declared_kinds_and_reject_cycles(self) -> None:
        source = """
pub fn View.one() -> View { build_two() }
priv fn build_two() -> View { View.three() }
pub fn View.three() -> View { View { kind:.Button } }
"""
        def resolve(text):
            factories = {(f"View.{fn.name}" if fn.owner == "View" else fn.name): fn
                         for fn in catalog._parse_functions(text, "fixture.blood")}
            return catalog._resolve_view_kind(factories["View.one"], factories, {"Button"})
        self.assertEqual(resolve(source), "Button")
        for invalid in ["View.one()", "View.absent()", "unregistered()", "View { kind:.Unsupported }"]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                resolve(source.replace("View { kind:.Button }", invalid))

    def test_catalog_tracks_source_validator_and_default_changes(self) -> None:
        version, files, orig_tar, recipes, workspace = _shipped_inputs()
        mutated = dict(files)
        mutated["src/animation.blood"] = mutated["src/animation.blood"].replace(
            b"16666666u64", b"12500000u64"
        )
        mutated["src/view_check.blood"] = mutated["src/view_check.blood"].replace(b"if depth > 96", b"if depth > 64")
        mutated["src/widgets.blood"] = mutated["src/widgets.blood"].replace(
            b"pub enter_ms: u32 = 160", b"pub enter_ms: u32 = 200"
        ).replace(
            b"pub tabs: f32 = 0.18", b"pub tabs: f32 = 0.25"
        )
        mutated["src/edits.blood"] = mutated["src/edits.blood"].replace(
            b"batch.edits.len() > 32", b"batch.edits.len() > 16"
        )
        mutated["src/segmented.blood"] = mutated["src/segmented.blood"].replace(
            b"if count != 1", b"if count != 2"
        )
        mutated["src/form_field.blood"] = mutated["src/form_field.blood"].replace(
            b"pub required: bool = false", b"pub required: bool = true"
        )
        mutated["src/button_content.blood"] = mutated["src/button_content.blood"].replace(
            b"button.alternate = on.clone()",
            b"let spare = View.icon_action(name, label, off, resolved, hint)\n"
            b"    spare.alternate = on.clone()",
        )
        mutated_tar = package.runtime(mutated)
        doc = catalog.build(version, mutated_tar, recipes, workspace=workspace)

        by_name = {item["name"]: item for item in doc["controls"]}
        self.assertEqual(doc["limits"]["view"]["max_depth"], 64)
        self.assertEqual(doc["limits"]["motion"]["refresh_hz_fallback"], 80)
        self.assertEqual(doc["motion"]["defaults"]["enter_ms"], 200)
        self.assertEqual(doc["motion"]["reveal"]["enter_ms"], 200)
        self.assertEqual(doc["motion"]["segmented"]["seconds"], 0.25)
        self.assertEqual(doc["limits"]["edits"]["max_batch_edits"], 16)
        self.assertEqual(by_name["segmented"]["children"]["selected_count"], 2)
        self.assertEqual(by_name["icon_toggle"]["actions"]["payload"], "Change.Press")
        self.assertTrue(doc["defaults"]["form_field"]["required"])
        self.assertEqual(
            by_name["form_field"]["options"][2],
            {"name": "required", "type": "bool", "default": True},
        )
        self.assertEqual(doc["runtime_sha256"], sha256(mutated_tar).hexdigest())
        self.assertNotEqual(doc["runtime_sha256"], sha256(orig_tar).hexdigest())

    def test_one_download_contains_the_complete_app_source_and_windows_demos(self):
        version, files, tar, _, _ = _shipped_inputs()
        app = package.app_files(version, tar)
        demo = {"gallery.exe": b"demo", "assets/atlas/0.jpg": b"image"}
        data = package.distribution(app, files, demo)
        with zipfile.ZipFile(io.BytesIO(data)) as bundle:
            for prefix, entries in (("App", app), ("Framework", files), ("Windows", demo)):
                for name, content in entries.items():
                    self.assertEqual(bundle.read(f"{prefix}/{name}"), content)
            self.assertIn("README.md", bundle.namelist())
            self.assertIn("Framework/src/premium.blood", bundle.namelist())
            self.assertIn("Framework/native/premium_win.inc", bundle.namelist())
            self.assertFalse(any(path.endswith(".zip") for path in bundle.namelist()))

    def test_recipe_explorer_matches_all_tokens_in_catalog_order(self) -> None:
        rows = [
            {"test": "ui-button--variants", "controls": ["button"], "elements": []},
            {"test": "slider", "symbol": "gain_row", "controls": [], "elements": ["slider"]},
        ]
        def search(query):
            return list(recipe_search.filtered_recipes(rows, query))

        self.assertEqual(search("  "), rows)
        self.assertEqual(search("VaRiants\tBUTTON"), rows[:1])
        self.assertEqual(search("ui-button ·"), rows[:1])
        self.assertEqual(search("ROW gain_ slider"), rows[1:])
        self.assertEqual(search("button slider"), [])

    def test_recipe_labels_and_ascii_case_match_gallery(self) -> None:
        for prefix in ("ui-", "rune-", "components-", ""):
            self.assertEqual(recipe_search.story_label(prefix + "drag-drop--a--b"), "drag drop · a  b")
        row = {"test": "ui-Édit--menu", "controls": [], "elements": []}
        self.assertEqual(list(recipe_search.filtered_recipes([row], "ÉDIT\u2003· menu")), [row])
        self.assertEqual(list(recipe_search.filtered_recipes([row], "édit")), [])

    def test_run_recipe_isolates_the_selected_test_and_preserves_exit_status(self) -> None:
        rows = [
            {"test": "edit title", "controls": ["button"], "elements": []},
            {"test": "edit title and save", "controls": ["field"], "elements": []},
        ]
        with patch.object(recipe_search.subprocess, "run") as launch:
            button = list(recipe_search.filtered_recipes(rows, "button"))
            with self.assertRaisesRegex(ValueError, "Cannot isolate BLOOD test"):
                recipe_search.run_recipe(rows, button)
            launch.assert_not_called()
            launch.return_value.returncode = 7
            field = list(recipe_search.filtered_recipes(rows, "field"))
            self.assertEqual(recipe_search.run_recipe(rows, field), 7)
            self.assertEqual(launch.call_args.args[0], ["blood", "test", "-k", "edit title and save"])
            self.assertNotIn("BLOOD_DB", launch.call_args.kwargs["env"])

    def test_project_write_failure_preserves_empty_destination_and_allows_retry(self) -> None:
        with tempfile.TemporaryDirectory() as temp, patch.object(package, "local_files", return_value={
            "package.blood": b'version: "0.5.0"'
        }), patch.object(package, "app_files") as files:
            target = Path(temp)
            files.return_value = {"desk/main.blood": b"app", "desk/main.blood/conflict": b""}
            with self.assertRaises(OSError):
                package.new_project(target, no_git=True)
            self.assertEqual(list(target.iterdir()), [])
            files.return_value = {"desk/main.blood": b"app", "desk/recipes.blood": b"recipes"}
            package.new_project(target, no_git=True)
            self.assertEqual((target / "desk/recipes.blood").read_bytes(), b"recipes")

    def test_project_refuses_symlink_to_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            real = Path(temp) / "real"
            real.mkdir()
            link = Path(temp) / "link"
            try:
                link.symlink_to(real, target_is_directory=True)
            except OSError as error:
                self.skipTest(f"Cannot create directory symlinks on this host ({error})")
            with self.assertRaisesRegex(ValueError, "symlink"):
                package.new_project(link)
            self.assertEqual(list(real.iterdir()), [])

    def test_new_project_skips_git_in_a_parent_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as temp, patch.object(package, "local_files", return_value={
            "package.blood": b'version: "0.5.0"'
        }), patch.object(package, "app_files", return_value={"README.md": b"starter"}), patch.object(
            package.subprocess, "run"
        ) as run:
            root = Path(temp)
            (root / ".git").write_text("gitdir: elsewhere")
            target = root / "empty"
            target.mkdir()
            package.new_project(target)
            self.assertEqual((target / "README.md").read_bytes(), b"starter")
            run.assert_not_called()

    def test_new_project_matches_portable_app_and_refuses_existing_content(self) -> None:
        version, _, tar, _, _ = _shipped_inputs()
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "nested" / "demo"
            package.new_project(target, no_git=True)
            with zipfile.ZipFile(io.BytesIO(package.starter(version, tar))) as app:
                self.assertEqual({p.relative_to(target).as_posix(): p.read_bytes()
                                  for p in target.rglob("*") if p.is_file()},
                                 {name: app.read(name) for name in app.namelist()})
            output = subprocess.check_output(
                [sys.executable, "-B", "tools/recipes.py", "SLIDER", "mixer"], cwd=target, text=True)
            self.assertIn("desk/recipes.blood", output)
            self.assertIn("typed mixer", output)
            for terms in ([], ["unknown-recipe-name"]):
                result = subprocess.run(
                    [sys.executable, "-B", "tools/recipes.py", "--run", *terms],
                    cwd=target, text=True, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn("--run requires one matching example", result.stderr)
            main = target / "desk/main.blood"
            main.write_bytes(b"local changes")
            with self.assertRaisesRegex(FileExistsError, "not empty"):
                package.new_project(target)
            self.assertEqual(main.read_bytes(), b"local changes")

    def test_starter_zip_is_deterministic_bound_and_verified(self) -> None:
        version, _files, tar, _recipes, _workspace = _shipped_inputs()
        first = package.starter(version, tar)
        second = package.starter(version, tar)
        self.assertEqual(first, second)

        with zipfile.ZipFile(io.BytesIO(first)) as bundle:
            names = set(bundle.namelist())
            self.assertIn("assets/atlas/README.md", names)
            self.assertNotIn("assets/InterVariable.ttf", names)
            self.assertIn(b'salty.install_font("assets/Inter.ttc")', bundle.read("desk/main.blood"))
            self.assertEqual(bundle.read("assets/Inter-LICENSE.txt"),
                             package.source_bytes(package.ROOT / "assets/sona/Inter-LICENSE.txt"))
            fonts = bundle.read("assets/Inter.ttc")
            self.assertEqual(fonts, (package.ROOT / "assets/Inter.ttc").read_bytes())
            self.assertEqual(struct.unpack_from(">4sII", fonts), (b"ttcf", 0x10000, 3))
            # Undo only the collection-relative offsets. Every other byte must match
            # Rune 4db55851's Inter Regular, Medium and SemiBold, in that order.
            offsets = (*struct.unpack_from(">III", fonts, 12), len(fonts))
            for i, digest in enumerate((
                "40d692fce188e4471e2b3cba937be967878f631ad3ebbbdcd587687c7ebe0c82",
                "97ad806f526e41546d46365bb3a393145f75b7b1568913db74549ad8b8dba872",
                "78a843fade9d4612a5567302fb595b56976eb5fcebf4fea5a5912d638bafcde3",
            )):
                start = offsets[i]
                face = bytearray(fonts[start:offsets[i+1]])
                count, = struct.unpack_from(">H", face, 4)
                for j in range(count):
                    field = 20 + 16*j
                    absolute, = struct.unpack_from(">I", face, field)
                    struct.pack_into(">I", face, field, absolute-start)
                self.assertEqual(sha256(face).hexdigest(), digest)
            self.assertIn("AGENTS.md", names)
            self.assertEqual(bundle.read("tools/compiler_env.py"), package.source_bytes(package.ROOT/"tools/compiler_env.py"))
            for name in ("offscreen.py", "scene.blood.in", "bitmap.cpp.in"):
                self.assertEqual(bundle.read("tools/premium/" + name), package.source_bytes(package.ROOT/"tools/premium"/name))
            for i in range(7):
                path = f"assets/atlas/{i}.jpg"
                self.assertEqual(bundle.read(path), (package.ROOT / path).read_bytes())
            for required in ("components.json", "desk/recipes.blood", "desk/main.blood", "salty.lock", "README.md"):
                self.assertIn(required, names)
            raw_catalog = bundle.read("components.json")
            self.assertNotIn(b"\r\n", raw_catalog)
            self.assertNotIn("\u2014", raw_catalog.decode("utf-8"))
            self.assertNotIn("\u2014", bundle.read("desk/recipes.blood").decode("utf-8"))
            self.assertNotIn("\u2014", bundle.read("README.md").decode("utf-8"))
            parsed = json.loads(raw_catalog.decode("utf-8"))
            self.assertEqual(parsed["runtime_sha256"], sha256(tar).hexdigest())

        with tempfile.TemporaryDirectory(prefix="salty-catalog-") as tmp:
            work = Path(tmp)
            with zipfile.ZipFile(io.BytesIO(first)) as bundle:
                bundle.extractall(work)
            # Preview must be able to import its compiler environment without
            # access to a framework checkout or the developer's PYTHONPATH.
            preview = subprocess.run([sys.executable, "-I", "-B", "tools/premium/offscreen.py", "--help"],
                                     cwd=work, text=True, capture_output=True)
            self.assertEqual(preview.returncode, 0, preview.stderr)
            verified = catalog.verify_starter(work, version, tar)
            self.assertEqual(verified["runtime_sha256"], sha256(tar).hexdigest())

            workspace = work / "workspace.blood"
            original = workspace.read_bytes()
            workspace.unlink()
            with self.assertRaisesRegex(ValueError, "missing workspace.blood"):
                catalog.verify_starter(work, version, tar)
            for bad_pin in (b'// toolchain: "0.0.27"', b'toolchain: ""',
                            b'toolchain: "0.0.27"\n toolchain: "0.0.26"'):
                with self.subTest(pin=bad_pin):
                    workspace.write_bytes(original.replace(b'toolchain: "0.0.27"', bad_pin))
                    with self.assertRaisesRegex(ValueError, "one toolchain pin"):
                        catalog.verify_starter(work, version, tar)
            workspace.write_bytes(original.replace(b"0.0.27", b"0.0.26"))
            with self.assertRaisesRegex(ValueError, "does not match pinned BLOOD"):
                catalog.verify_starter(work, version, tar)
            workspace.write_bytes(original)

            # Tampering with runtime_sha256 in components.json fails verification.
            tampered = dict(verified)
            tampered["runtime_sha256"] = "0" * 64
            (work / "components.json").write_bytes(catalog.render(tampered))
            with self.assertRaises(ValueError):
                catalog.verify_starter(work, version, tar)

            # Restore components.json and tamper with salty.lock digest.
            (work / "components.json").write_bytes(raw_catalog)
            orig_lock = (work / "salty.lock").read_bytes()
            (work / "salty.lock").write_bytes(f"{version} {'0' * 64}\n".encode("utf-8"))
            with self.assertRaises(ValueError):
                catalog.verify_starter(work, version, tar)
            (work / "salty.lock").write_bytes(orig_lock)

            # Deleting desk/recipes.blood fails verification.
            (work / "desk/recipes.blood").unlink()
            with self.assertRaises(ValueError):
                catalog.verify_starter(work, version, tar)


class StaleRecipeAndFixtureTests(unittest.TestCase):
    def test_stale_recipes_fail_validation(self) -> None:
        version, files, tar, recipes, workspace = _shipped_inputs()
        recipes_text = recipes["desk/recipes.blood"].decode("utf-8")

        def mutated_recipes(new_recipes_text: str) -> dict[str, bytes]:
            updated = dict(recipes)
            updated["desk/recipes.blood"] = new_recipes_text.encode("utf-8")
            return updated

        cases: list[tuple[str, str, str]] = [
            (
                "missing_keypad_callback",
                recipes_text.replace('decimal:true }) { key => key }', 'decimal:true })', 1),
                "salty.number_pad expects 3..3 args, got 2",
            ),
            (
                "missing_element_message",
                recipes_text.replace('salty.button("open",title,NoteAction.Open(id))', 'salty.button("open",title)', 1),
                "salty.button expects 3..4 args, got 2",
            ),
            (
                "unknown_view_constructor",
                recipes_text.replace(
                    'salty.View.section("library"',
                    'let _ = salty.View.nonexistent("x")\n    salty.View.section("library"',
                    1,
                ),
                "nonexistent",
            ),
            (
                "missing_required_arg",
                recipes_text.replace(
                    'salty.View.slider("gain", "Gain", gain, .{ length: 32.0 }, 0.0, 1.0, 0.1)',
                    'salty.View.slider("gain", "Gain")',
                    1,
                ),
                "expects 3..10 args",
            ),
            (
                "too_many_args",
                recipes_text.replace(
                    'salty.View.space("fill", .{ length: 8.0 })',
                    'salty.View.space("fill", .{}, 1)',
                    1,
                ),
                "expects 1..2 args",
            ),
            (
                "unknown_view_method",
                recipes_text.replace(
                    'salty.View.space("fill", .{ length: 8.0 })',
                    'salty.View.space("fill", .{ length: 8.0 }).bogus(1)',
                    1,
                ),
                "bogus",
            ),
            (
                "wrong_method_arity",
                recipes_text.replace(".on(PlayerAction.Next)", ".on()", 1),
                "View.on expects 1..1 args",
            ),
            (
                "action_on_non_interactive_control",
                recipes_text.replace(
                    'salty.View.caption("artist","Harbor")',
                    'salty.View.caption("artist","Harbor").on(PlayerAction.Queue)',
                    1,
                ),
                "does not accept .on",
            ),
            (
                "unknown_icon_constructor",
                recipes_text.replace("salty.Icon.queue()", "salty.Icon.ghost()", 1),
                "ghost",
            ),
            (
                "wrong_icon_arity",
                recipes_text.replace("salty.Icon.play()", 'salty.Icon.play("extra")', 1),
                "salty.Icon.play expects 0..0 args",
            ),
            (
                "unknown_explicit_style_field",
                recipes_text.replace("salty.Style { intent: .Quiet }", "salty.Style { bogus: 1 }", 1),
                "unknown Style field 'bogus'",
            ),
            (
                "unknown_implicit_style_field",
                recipes_text.replace(".{ gap: 8.0 }", ".{ bogus: 8.0 }", 1),
                "unknown Style field 'bogus'",
            ),
            (
                "unknown_button_intent_variant",
                recipes_text.replace("salty.Style { intent: .Quiet }", "salty.Style { intent: .Ghost }", 1),
                "unknown ButtonIntent",
            ),
            (
                "unknown_implicit_form_field_option",
                recipes_text.replace('.{ help: "Nearest mirror" }', '.{ bogus: "Nearest mirror" }', 1),
                "unknown FormField field 'bogus'",
            ),
            (
                "unknown_explicit_form_field_option",
                recipes_text.replace('.{ help: "Nearest mirror" }', 'salty.FormField { bogus: "Nearest mirror" }', 1),
                "unknown FormField field 'bogus'",
            ),
            (
                "action_on_segmented",
                recipes_text.replace(
                    ".{ selected: density == .Auto }).on(SettingsIntent.Auto)\n        ]),",
                    ".{ selected: density == .Auto }).on(SettingsIntent.Auto)\n        ]).on(SettingsIntent.Auto),",
                    1,
                ),
                "does not accept .on",
            ),
            (
                "action_on_form_field",
                recipes_text.replace(
                    '.{ help: "Nearest mirror" })',
                    '.{ help: "Nearest mirror" }).on(SettingsIntent.Host)',
                    1,
                ),
                "does not accept .on",
            ),
            (
                "form_field_missing_required_arg",
                recipes_text.replace(
                    'salty.View.form_field("region", "Region",\n'
                    '            salty.View.picker("choice", location, "Choose region", "Find region"),\n'
                    '            .{ help: "Nearest mirror" })',
                    'salty.View.form_field("region", "Region")',
                    1,
                ),
                "expects 3..5 args",
            ),
            (
                "uncalled_recipe_helper",
                recipes_text.split('test "transport', 1)[0]
                + 'test "transport'
                + recipes_text.split('test "transport', 1)[1].replace("transport(", "ignored("),
                "not exercised by any test",
            ),
            (
                "no_test_block",
                recipes_text.split('\ntest "', 1)[0] + "\n",
                "no runnable test block",
            ),
            (
                "negative_only_does_not_cover_control",
                recipes_text.replace(
                    'salty.View.badge("time","2:56",.{ length: 64.0 })',
                    'salty.View.space("time",.{ length: 64.0 })',
                    1,
                ).replace(
                    'assert !salty.View.slider("bad", "Gain", 0.5, .{}, 1.0, 0.0).valid()',
                    'assert !salty.View.slider("bad", "Gain", 0.5, .{}, 1.0, 0.0).valid()\n    assert !salty.View.badge("b", "x").valid()',
                    1,
                ),
                "badge",
            ),
        ]

        for label, bad_text, expected_fragment in cases:
            with self.subTest(case=label):
                self.assertNotEqual(bad_text, recipes_text, "Recipe fixture no longer matches the mutation")
                with self.assertRaises(ValueError) as ctx:
                    catalog.build(version, tar, mutated_recipes(bad_text), workspace=workspace)
                self.assertIn(expected_fragment, str(ctx.exception))

        # Adding a new shipped View constructor without a runnable recipe fails.
        with self.subTest(case="uncovered_new_view_constructor"):
            mutated = dict(files)
            mutated["src/button_content.blood"] += (
                b'\npub fn View.chip(name: str, caption: str, style: Style = .{}) -> View {\n'
                b'    View { name: name.clone(), kind: .Badge, caption: caption.clone(), children: [], style }\n'
                b'}\n'
            )
            with self.assertRaises(ValueError) as ctx:
                catalog.build(version, package.runtime(mutated), recipes, workspace=workspace)
            self.assertIn("chip", str(ctx.exception))

        # Adding a new shipped builtin Icon without a runnable recipe fails.
        with self.subTest(case="uncovered_new_builtin_icon"):
            mutated = dict(files)
            mutated["src/icons.blood"] += b'\npub fn Icon.test_wedge() -> Icon { Icon.filled("M12 2 L15 22 L9 22 Z") }\n'
            with self.assertRaises(ValueError) as ctx:
                catalog.build(version, package.runtime(mutated), recipes, workspace=workspace)
            self.assertIn("test_wedge", str(ctx.exception))

        # Adding a required parameter to an existing View constructor invalidates the existing recipe.
        with self.subTest(case="shipped_signature_drift"):
            mutated = dict(files)
            mutated["src/flow.blood"] = mutated["src/flow.blood"].replace(
                b"pub fn View.body(name: str, caption: str, style: Style = .{}) -> View",
                b"pub fn View.body(name: str, caption: str, tone: str, style: Style = .{}) -> View",
                1,
            )
            with self.assertRaises(ValueError) as ctx:
                catalog.build(version, package.runtime(mutated), recipes, workspace=workspace)
            self.assertIn("salty.View.body expects 3..4 args, got 2", str(ctx.exception))

        # Renaming a FormField option field in source invalidates the recipe literal.
        with self.subTest(case="form_field_option_drift"):
            mutated = dict(files)
            mutated["src/form_field.blood"] = mutated["src/form_field.blood"].replace(
                b'pub help: str = ""',
                b'pub hint: str = ""',
                1,
            )
            with self.assertRaises(ValueError) as ctx:
                catalog.build(version, package.runtime(mutated), recipes, workspace=workspace)
            self.assertIn("unknown FormField field 'help'", str(ctx.exception))

        # Version mismatch between version argument and package.blood fails.
        with self.subTest(case="version_mismatch"):
            with self.assertRaises(ValueError):
                catalog.build("v9.9.9", tar, recipes, workspace=workspace)

    def test_verify_synthetic_fixture_reads_original_tar_not_disk(self) -> None:
        version, _files, tar, _recipes, _workspace = _shipped_inputs()
        marker = b"\n// Local-only change\n"
        with tarfile.open(fileobj=io.BytesIO(tar), mode="r:") as bundle:
            original = {entry.name: bundle.extractfile(entry).read() for entry in bundle if entry.isfile()}

        with patch.object(package, "local_files", side_effect=AssertionError("must not re-read disk")):
            synth = verify.synthetic_files(tar, version, "v0.99.1", marker)

        self.assertEqual(set(synth.keys()), set(original.keys()))
        self.assertIn(b'version: "0.99.1"', synth["package.blood"])
        self.assertEqual(synth["src/app.blood"], original["src/app.blood"] + marker)
        for name, blob in original.items():
            if name not in ("package.blood", "src/app.blood"):
                self.assertEqual(synth[name], blob)

        verify_src = (REPO_ROOT / "tools" / "release" / "verify.py").read_text(encoding="utf-8")
        self.assertNotIn("package.local_files", verify_src)
        self.assertIn('(work / "desk/recipes.blood").unlink()', verify_src)
        self.assertNotIn("\u2014", verify_src)


if __name__ == "__main__":
    unittest.main()
