"""Offline checks for the prepublication Counter upgrade verifier."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/release"))
import upgrade


class UpgradeChecks(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "build/upgrade-051"
        scratch.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tar = self.root / f"SaltyUI-{upgrade.CURRENT}.tar"
        self.tar.write_bytes(upgrade.package.runtime({"sample": b"original"}))
        self.digest = sha256(self.tar.read_bytes()).hexdigest()
        self.line = f"{self.digest}  {self.tar.name}\n"
        self.mirror = self.root / "mirror"

    def test_migrate_only_the_historical_workspace_pin(self):
        workspace = self.root / "workspace.blood"
        template = b'Workspace {\r\n    members: ["salty", "desk"]\r\n    toolchain: "%s"\r\n}\r\n'
        for old in upgrade.BASELINES:
            with self.subTest(old=old):
                workspace.write_bytes(template % upgrade.TOOLCHAINS[old].encode())
                self.assertEqual(upgrade.migrate_workspace(workspace, old), template % b"0.0.30")
                self.assertEqual(workspace.read_bytes(), template % b"0.0.30")
        for invalid in (template % b"0.0.26", (template % b"0.0.27") * 2):
            workspace.write_bytes(invalid)
            with self.assertRaisesRegex(RuntimeError, "Unexpected starter toolchain"):
                upgrade.migrate_workspace(workspace, "v0.5.0")
            self.assertEqual(workspace.read_bytes(), invalid)

    def test_wrong_pin_or_ambiguous_manifest_never_stages(self):
        wrong = "0" * 64
        for pin, sums in [(wrong, self.line), (self.digest, ""), (self.digest, self.line * 2),
                          (self.digest, self.line.replace(self.digest, wrong))]:
            with self.subTest(pin=pin, sums=sums):
                (self.root / "SHA256SUMS").write_text(sums, encoding="ascii")
                with self.assertRaises(RuntimeError):
                    upgrade.stage_candidate(self.root, pin, self.mirror)
                self.assertFalse(self.mirror.exists())

    def test_valid_manifest_stages_only_tar_and_sums(self):
        sums = (self.line + "0" * 64 + "  unrelated.zip\n").encode()
        (self.root / "SHA256SUMS").write_bytes(sums)
        upgrade.stage_candidate(self.root, self.digest, self.mirror)
        staged = self.mirror / upgrade.CURRENT
        self.assertEqual({p.name: p.read_bytes() for p in staged.iterdir()},
                         {self.tar.name: self.tar.read_bytes(), "SHA256SUMS": sums})

    def test_rollback_detects_edits_and_leftover_files(self):
        cache = self.root / ".salty-cache"
        cache.mkdir()
        (cache / f"{self.digest}.tar").write_bytes(self.tar.read_bytes())
        (self.root / "salty.lock").write_bytes(f"{upgrade.CURRENT} {self.digest}\n".encode())
        library = self.root / "salty"
        library.mkdir()
        (library / ".salty-managed").write_bytes(b"manifest")
        (library / "sample").write_bytes(b"original")
        self.assertEqual(len(upgrade.verify_install(self.root, upgrade.CURRENT, self.digest)), 2)
        for name in ("extra", "sample"):
            with self.subTest(name=name):
                (library / name).write_bytes(b"unexpected")
                with self.assertRaisesRegex(RuntimeError, "Staged contents differ"):
                    upgrade.verify_install(self.root, upgrade.CURRENT, self.digest)
                (library / name).unlink()


if __name__ == "__main__":
    unittest.main()
