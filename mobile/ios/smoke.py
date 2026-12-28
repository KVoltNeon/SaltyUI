"""Launch a temporary simulator using an already-installed iPhone runtime."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time


def sim(*args, timeout=30):
    start = time.monotonic()
    print(f"simctl {args[0]} (timeout {timeout}s)", flush=True)
    result = subprocess.check_output(
        ["xcrun", "simctl", *args], timeout=timeout, text=True
    ).strip()
    print(f"simctl {args[0]} completed in {time.monotonic() - start:.1f}s", flush=True)
    return result


def device_pair():
    # The first query starts CoreSimulator on a cold hosted runner.
    devices = json.loads(sim("list", "devices", "available", "-j", timeout=120))["devices"]
    options = []
    for runtime, entries in devices.items():
        if ".iOS-" not in runtime:
            continue
        version = tuple(int(n) for n in re.findall(r"\d+", runtime.split(".iOS-")[-1]))
        if version < (17, 4):
            continue
        for device in entries:
            kind = device.get("deviceTypeIdentifier", "")
            if "iPhone" in kind:
                options.append((version, kind, runtime))
    return max(options)[1:] if options else None


def main():
    pair = device_pair()
    if pair is None:
        print("::warning::No compatible installed iPhone simulator. Build checks only.")
        return
    print("Creating simulator", *pair, flush=True)
    udid = sim("create", "SaltyUI Lights smoke test", *pair)
    if not re.fullmatch(r"[a-fA-F0-9-]{36}", udid):
        raise RuntimeError(f"Unexpected device identifier {udid}")
    try:
        sim("boot", udid)
        sim("bootstatus", udid, timeout=180)
        sim("install", udid, str(Path(sys.argv[1]).resolve()), timeout=120)
        bundle = "org.saltyui.lights"
        print(sim("launch", udid, bundle, "--salty-smoke", timeout=120), flush=True)
        data = Path(sim("get_app_container", udid, bundle, "data"))
        result = data / "Documents" / "lights-check.txt"
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            if result.is_file():
                if result.read_text() != "passed":
                    raise RuntimeError("Simulator app reported a failed frame or event check")
                print("iOS simulator drew the view, handled cancellation and activated the switch.")
                return
            time.sleep(0.25)
        raise TimeoutError("No report after 35 seconds from the simulator app")
    finally:
        try:
            sim("shutdown", udid)
        finally:
            sim("delete", udid)


if __name__ == "__main__":
    main()
