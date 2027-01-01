"""Offline checks for the capability matrix and the separate motion study."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools import reference_space as space
from tools.comparison.rune import compare
from tools.inventory import rune_study as study


class RuneStudyTests(unittest.TestCase):
    definitions = "\n".join(f"{key}: {study.BASE}/{path}".rstrip("/") for key, path in study.ORIGINS.items())
    row = "| Input | [K]/controls/text_input/area | partial | [Code](../../src/app.blood) | [Test](../../tests/render/animation_tests.blood) | Check IME. |"

    def test_active_budget_includes_reservation_and_reports_archive_separately(self):
        with TemporaryDirectory() as tmp, patch.object(space, "ROOT", Path(tmp)), \
                patch.object(space.shutil, "disk_usage") as disk, redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            disk.return_value.free = 20 * space.GB
            self.assertEqual(space.main(["--reserve-mb", "9999"]), 0)
            self.assertEqual(space.main(["--reserve-mb", "10000"]), 1)
            disk.return_value.free = 500_000
            self.assertEqual(space.main(["--reserve-mb", "1"]), 1)
            self.assertIn("archived", out.getvalue())

    def test_windows_long_paths_preserve_device_and_unc_prefixes(self):
        for path, extended in (
            (r"C:\cache", r"\\?\C:\cache"),
            (r"\\server\share\cache", r"\\?\UNC\server\share\cache"),
            (r"\\.\C:\cache", r"\\.\C:\cache"),
        ):
            with self.subTest(path=path):
                self.assertEqual(space.windows_long_path(path), extended)
                self.assertEqual(space.windows_long_path(extended), extended)

    @unittest.skipUnless(os.name == "nt", "Windows path limit")
    def test_reference_size_includes_deep_cache_entries(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            item = Path(space.windows_long_path(str(root))) / ("a" * 140) / ("b" * 140)
            item.parent.mkdir()
            try:
                item.write_bytes(b"cache")
                self.assertEqual(space.usage(root), root.stat().st_size + item.parent.stat().st_size + 5)
            finally:
                item.unlink(missing_ok=True)

    def test_reference_size_counts_hard_links_once_and_independent_copies_twice(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            item = root / "fixture"
            item.write_bytes(b"x" * 65536)
            (root / "alias").hardlink_to(item)
            copy = root / "copy"
            copy.write_bytes(item.read_bytes())
            info = root.stat()
            folder = info.st_blocks * 512 if hasattr(info, "st_blocks") else info.st_size
            self.assertEqual(space.usage(root), folder + space.usage(item) + space.usage(copy))

    @unittest.skipIf(os.name == "nt", "creating symbolic links can require Windows developer mode")
    def test_reference_size_ignores_link_cycles(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "loop").symlink_to(root)
            self.assertEqual(space.usage(root), root.stat().st_blocks * 512)

    def test_default_checkout_skips_nonrepositories_and_prefers_legacy_git_layouts(self):
        with TemporaryDirectory() as tmp:
            refs = Path(tmp)
            legacy = refs / "rune-study"
            versioned = refs / f"rune-study-{study.PIN['rev'][:8]}"
            self.assertEqual(study.default_checkout(refs), legacy)
            (versioned / ".git").mkdir(parents=True)
            self.assertEqual(study.default_checkout(refs), versioned)
            legacy.touch()
            self.assertEqual(study.default_checkout(refs), versioned)
            legacy.unlink()
            legacy.mkdir()
            self.assertEqual(study.default_checkout(refs), versioned)
            (legacy / ".git").touch()
            self.assertEqual(study.default_checkout(refs), legacy)
            (legacy / ".git").unlink()
            (legacy / "HEAD").touch()
            (legacy / "objects").mkdir()
            self.assertEqual(study.default_checkout(refs), legacy)

    def test_explicit_checkout_reads_full_pin_without_discovery(self):
        with patch.object(sys, "argv", ["rune_study.py", "--rune", "custom"]), \
                patch.object(study, "default_checkout") as discover, \
                patch.object(study.subprocess, "check_output", return_value=b"") as git, \
                patch.object(study, "matrix", return_value={}):
            with self.assertRaisesRegex(ValueError, "Empty API index"):
                study.main()
        discover.assert_not_called()
        rev = study.PIN["rev"]
        prefix = ["git", "-C", Path("custom")]
        self.assertEqual([call.args[0] for call in git.call_args_list], [
            prefix + ["ls-tree", "-r", "--name-only", "-z", rev],
            prefix + ["show", f"{rev}:docs/api-index.md"],
            prefix + ["show", f"{rev}:docs/kit-api-index.md"],
        ])

    def test_shipped_matrix_has_current_pin_and_local_evidence(self):
        rows = study.matrix(study.MATRIX.read_text(encoding="utf8"))
        self.assertTrue(rows)
        self.assertEqual(study.PIN["rev"], compare.PINS["rune_study"]["rev"])
        self.assertNotEqual(study.PIN["rev"], compare.PINS["rune"]["rev"])

    def test_stale_pin_duplicate_name_or_unsubstantiated_claim_fails(self):
        text = self.definitions + "\n" + self.row
        self.assertIn("Input", study.matrix(text))
        for bad in (text.replace(study.PIN["rev"], "HEAD"), text + "\n" + self.row,
                    text.replace("partial", "verified"), text.replace("Check IME.", "-"),
                    text.replace("../../src/app.blood", "../../does-not-exist"),
                    text.replace("[Code](../../src/app.blood)", "-")):
            with self.subTest(row=bad.splitlines()[-1]), self.assertRaises(ValueError):
                study.matrix(bad)

    def test_nested_packages_and_index_families_require_exact_names(self):
        paths = ["crates/rune-kit-core/src/controls/text_input/area.rs",
                 "crates/rune-kit-core/src/controls/text_input/field.rs",
                 "crates/rune-el/src/el/tx.rs", "crates/rune-el/src/el/tx/keys.rs"]
        files = {*paths, "Cargo.toml", "crates/rune-kit-core/Cargo.toml", "crates/rune-el/Cargo.toml",
                 "examples/motion/another/Cargo.toml", "tools/other/Cargo.toml"}
        index = "\n".join(f"- item [{path}:1]" for path in paths)
        required, packages, counts = study.scope(files, {"test": index})
        self.assertEqual((packages, counts["test"]), (4, 4))
        self.assertEqual(required, {"[C]/rune-kit-core", "[C]/rune-el", "[X]/motion/another", "[R]/tools/other",
                                    "[K]/controls/text_input/area", "[K]/controls/text_input/field",
                                    "[E]/el/tx", "[E]/el/tx/keys"})
        refs = list(required)
        links = study.check({"All": (refs, "missing", "")}, files, required)
        self.assertIn("/blob/", links["[E]/el/tx"])
        self.assertIn("/tree/", links["[X]/motion/another"])
        refs[refs.index("[E]/el/tx/keys")] = "[E]/el/tx"
        with self.assertRaisesRegex(ValueError, "Unmapped sources"):
            study.check({"All": (refs, "missing", "")}, files, required)
        with self.assertRaisesRegex(ValueError, "Missing pinned source"):
            study.check({"All": ([*required, "[E]/el/absent"], "missing", "")}, files, required)
        for bad in ("", "- malformed", "- item [crates/rune-el/src/absent.rs]"):
            with self.subTest(index=bad), self.assertRaises(ValueError):
                study.scope(files, {"test": bad})

    def test_focus_resolves_pinned_children_and_local_files_without_matching_gap_prose(self):
        rows = study.matrix(self.definitions + "\n" + self.row)
        stem = "crates/rune-kit-core/src/controls/text_input/area"
        files = {stem + suffix for suffix in (".rs", "_tests.rs", "/layout.rs", "/nested/hidden.rs")}
        links = study.check(rows, files, set(), urls=False)
        with redirect_stdout(StringIO()) as out:
            study.focus(rows, links, files, "AREA", 1)
        for value in ("Input (partial)", "Check IME.", stem + ".rs", stem + "_tests.rs", "layout.rs",
                      "src/app.blood", "tests/render/animation_tests.blood"):
            self.assertIn(value, out.getvalue())
        self.assertNotIn("hidden", out.getvalue())
        with self.assertRaisesRegex(ValueError, "No capability"):
            study.focus(rows, links, files, "IME", 1)

    def test_study_never_writes_inventory_golden_files(self):
        with patch.object(sys, "argv", ["compare.py", "--study", "--write"]), redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                compare.main()
        self.assertEqual(error.exception.code, 2)

    def test_reference_drift_is_distinct_from_blood_error(self):
        row = dict(case="spring", time_ns=1000, rune_position=1, rune_velocity=0, rune_active=True)
        saved = dict(rune_revision=compare.PINS["rune"]["rev"], samples=[row])
        self.assertEqual(compare.study_changes(saved, [dict(row, blood_position=2)]), 0)
        for field, value in (("rune_position", 2), ("rune_velocity", 1), ("rune_slope", 1), ("rune_active", False)):
            self.assertEqual(compare.study_changes(saved, [{**row, field: value}]), 1)
        for rows in ([], [dict(row, time_ns=999)], [dict(row, case="other")]):
            with self.assertRaises(SystemExit):
                compare.study_changes(saved, rows)
        with self.assertRaises(SystemExit):
            compare.study_changes(dict(saved, rune_revision=study.PIN["rev"]), [row])
