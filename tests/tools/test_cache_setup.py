"""Exercise the opt-in Linux cache setup in disposable home directories."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SETUP = Path(__file__).resolve().parents[2] / "tools/toolchain/setup-cache.sh"


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux shell startup")
class CacheSetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="salty home ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        blood = self.home / "blood"
        blood.write_text('#!/bin/sh\nprintf "%s\\n" "$BLOOD_CACHE_MAX_GB"\n')
        blood.chmod(0o755)
        self.env = dict(HOME=tmp.name, PATH=tmp.name + ":" + os.environ["PATH"],
                        SHELL="/bin/bash", TERM="dumb")

    def invoke(self, *args, success=True, **env):
        proc = subprocess.run(args, cwd=self.home, env={**self.env, **env}, stdin=subprocess.DEVNULL,
                              text=True, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode == 0, success, proc.stderr)
        return proc.stdout.strip()

    def check_shell(self, shell, *flags, **env):
        executable = shutil.which(shell)
        if not executable:
            self.skipTest(f"{shell} not installed")
        self.invoke(SETUP, SHELL=executable, **env)
        for value, expected in ((None, "2"), ("", "2"), ("4", "4"), ("off", "off")):
            override = {} if value is None else {"BLOOD_CACHE_MAX_GB": value}
            self.assertEqual(self.invoke(executable, *flags, "blood", **env, **override), expected)

    def test_bash(self):
        rc = self.home / ".bashrc"
        rc.write_text("export EXISTING=yes")
        profile = self.home / ".bash_login"
        profile.touch()
        self.check_shell("bash", "--noprofile", "-ic")
        self.assertTrue(rc.read_text().startswith("export EXISTING=yes\n"))
        self.assertFalse((self.home / ".bash_profile").exists())
        self.assertFalse((self.home / ".profile").exists())
        self.assertEqual(self.invoke("bash", "-c", '. "$HOME/.bash_login" && blood'), "2")
        before = rc.read_bytes(), profile.read_bytes()
        self.invoke(SETUP, "bash", BLOOD_CACHE_MAX_GB="9")
        self.assertEqual((rc.read_bytes(), profile.read_bytes()), before)

    def test_zsh(self):
        self.check_shell("zsh", "-c", ZDOTDIR=str(self.home / "zsh config"))

    @unittest.skipUnless(shutil.which("node"), "Node.js required for bridge builds")
    def test_bridge_builds_cap_cache_and_stop_on_compiler_failure(self):
        root = SETUP.parents[2]
        (self.home / "src").mkdir()
        for path in ("web/build.mjs", "web/build-bridge.mjs", "web/package.blood.in", "web/bridge.blood.in",
                     "mobile/build.mjs", "mobile/commands.h", "mobile/commands.c", "examples/hello.blood"):
            target = self.home / path
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(root / path, target)
        compiler = self.home / "blood"
        compiler.write_text('#!/bin/sh\nset -eu\ntest -s src/hello.blood\ntest -s package.blood\n'
                            'printf "%s %s %s\\n" "$1" "$BLOOD_CACHE_MAX_GB" "${BLOOD_DB-unset}"\nexit 23\n')
        for args in (["web/build.mjs"], ["mobile/build.mjs", "android-arm64", "--ir"]):
            for value, expected in (("off", "2"), ("9", "2"), ("1", "1")):
                result = subprocess.run(["node", *args], cwd=self.home, text=True, capture_output=True,
                                        env=dict(self.env, BLOOD_CACHE_MAX_GB=value, BLOOD_DB="external"), timeout=10)
                self.assertEqual(result.returncode, 23, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [f"build {expected} unset"])

    def test_fish(self):
        self.check_shell("fish", "-c", XDG_CONFIG_HOME=str(self.home / "fish config"))

    def test_refuse_unsupported_shell_or_linked_profile_before_writing(self):
        self.invoke(SETUP, "unknown", success=False)
        target = self.home / "dotfiles"
        target.write_text("# original")
        (self.home / ".profile").symlink_to(target)
        self.invoke(SETUP, success=False)
        self.assertEqual(target.read_text(), "# original")
        self.assertFalse((self.home / ".bashrc").exists())
