"""Run a local Windows validation command on a private, never activated desktop.

Requires pywin32. This is for local interaction tests, not display latency.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import uuid

import win32api
import win32event
import win32job
import win32process
import win32service


def desktop():
    return win32service.GetUserObjectInformation(
        win32service.GetThreadDesktop(win32api.GetCurrentThreadId()), 2)


def child(name, command):
    if not name.startswith("SaltyTest-") or desktop() != name:
        raise RuntimeError("Test driver is not isolated")
    # Verify that normal child processes inherit the private desktop too.
    probe = subprocess.check_output([sys.executable, "-B", __file__, "--identify"], text=True)
    if probe.strip() != name:
        raise RuntimeError("Child processes did not inherit isolation")
    print("Verified private desktop and child inheritance", flush=True)
    return subprocess.call(command)


def run(command, timeout):
    name = "SaltyTest-" + uuid.uuid4().hex
    desk = win32service.CreateDesktop(name, 0, 0x1ff, None)
    job = win32job.CreateJobObject(None, name + "-job")
    try:
        cls = win32job.JobObjectExtendedLimitInformation
        limits = win32job.QueryInformationJobObject(job, cls)
        limits["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job, cls, limits)
        start = win32process.STARTUPINFO()
        start.lpDesktop = name
        line = subprocess.list2cmdline([sys.executable, "-B", str(Path(__file__).resolve()),
                                       "--child", name, *command])
        process, thread, _, _ = win32process.CreateProcess(
            sys.executable, line, None, None, True, 4, None, os.getcwd(), start)
        try:
            win32job.AssignProcessToJobObject(job, process)
        except Exception:
            win32process.TerminateProcess(process, 1)
            raise
        win32process.ResumeThread(thread)
        if win32event.WaitForSingleObject(process, timeout * 1000) != win32event.WAIT_OBJECT_0:
            raise TimeoutError(f"Isolated check exceeded {timeout}s")
        return win32process.GetExitCodeProcess(process)
    finally:
        job.Close()
        desk.CloseDesktop()


if __name__ == "__main__":
    if sys.argv[1:] == ["--identify"]:
        print(desktop())
    elif sys.argv[1:2] == ["--child"]:
        sys.exit(child(sys.argv[2], sys.argv[3:]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--timeout", type=int, default=90)
        parser.add_argument("command", nargs=argparse.REMAINDER)
        args = parser.parse_args()
        if not args.command or args.timeout < 1:
            parser.error("Expected a positive timeout and a validation command")
        sys.exit(run(args.command, args.timeout))
