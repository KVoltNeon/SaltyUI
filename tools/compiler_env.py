"""Run BLOOD in an isolated workspace without changing the parent shell."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping


def child_env(is_windows: bool | None = None, base_env: Mapping[str, str] | None = None,
              *, cpu: str | None = None) -> dict[str, str]:
    env = dict(os.environ if base_env is None else base_env)
    if env.get("BLOOD_CACHE_MAX_GB") != "1":
        env["BLOOD_CACHE_MAX_GB"] = "2"
    if cpu is not None:
        env["BLOOD_CPU"] = cpu
    # A database inherited from another workspace can select unrelated tests.
    env.pop("BLOOD_DB", None)
    win = (os.name == "nt") if is_windows is None else is_windows
    if win:
        llvm_bin = Path(env.get("ProgramFiles", r"C:\Program Files")) / "LLVM" / "bin"
        if (llvm_bin / "clang.exe").is_file():
            current = env.get("PATH", "")
            parts = [p for p in current.split(os.pathsep) if p]
            if not parts or os.path.normcase(parts[0]) != os.path.normcase(str(llvm_bin)):
                env["PATH"] = str(llvm_bin) + (os.pathsep + current if current else "")
    return env
