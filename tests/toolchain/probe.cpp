#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
extern "C" uint64_t sui_probe_measure(const char *in, size_t len, char *out, size_t cap) {
    WCHAR text[64];
    int size = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, in, (int)len, text, 64);
    if (!size) return 0;
    return WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text, size, out, (int)cap, nullptr, nullptr);
}
