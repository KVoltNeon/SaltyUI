"""Choose a temporary 96 DPI mode on a disposable GitHub Windows VM only."""
import ctypes as c
import os
import struct


def main():
    if (os.name != "nt" or os.environ.get("GITHUB_ACTIONS") != "true" or
            os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise SystemExit("Only supported on a GitHub-hosted Windows runner")
    user = c.WinDLL("user32")
    user.SetProcessDpiAwarenessContext(c.c_void_p(-4))
    dpi = user.GetDpiForSystem()

    def resolution():
        return user.GetSystemMetrics(0), user.GetSystemMetrics(1)

    def usable():
        w, h = resolution()
        return w >= 1280 and h >= 900 and dpi == 96 and user.GetForegroundWindow()

    print("Hosted display", resolution(), dpi, "DPI")
    if dpi == 96 and not usable():
        # Enumerate DEVMODEW entries. Only use offered 32-bit modes. Zero
        # ChangeDisplaySettings flags leave the user's registry untouched.
        supported = {}
        for index in range(2048):
            mode = c.create_string_buffer(220)
            struct.pack_into("H", mode, 68, len(mode))
            if not user.EnumDisplaySettingsW(None, index, mode):
                break
            bpp, width, height = struct.unpack_from("III", mode, 168)
            if bpp == 32 and width >= 1280 and height >= 900:
                supported.setdefault((width, height), mode)
        print("Available review modes", sorted(supported))
        for size in sorted(supported, key=lambda k: (k != (1920, 1080), k[0]*k[1])):
            if user.ChangeDisplaySettingsW(supported[size], 0) == 0 and usable():
                break
    print("Desktop check", resolution(), dpi, "DPI", bool(usable()))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as out:
        print(f"available={int(bool(usable()))}", file=out)
    if not usable():
        print("::warning::The Windows pixel gate still requires an unobstructed 1280x900 96 DPI host")


if __name__ == "__main__":
    main()
