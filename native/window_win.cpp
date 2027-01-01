#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <windowsx.h>
#include <dwmapi.h>
#include <ole2.h>
#include <imm.h>
#include <shellapi.h>
#include <stdlib.h>
#include "window.h"

#ifndef CREATE_WAITABLE_TIMER_HIGH_RESOLUTION
#define CREATE_WAITABLE_TIMER_HIGH_RESOLUTION 0x00000002
#endif

namespace {
struct Message {
    SuiEvent event;
    Message *next;
    int len;
    char bytes[1];
};
// All calls including callbacks run on one STA. A queued event owns its UTF-8 payload.
Message *head, *tail;
HANDLE waitTimer;
LARGE_INTEGER qpcFreq;
bool ole;
struct Local {
    WCHAR high;
    bool tracking;
    bool inside;
    bool composing;
    bool has_ime;
    bool mediaKeys;
    uint32_t buttons;
    HMONITOR monitor;
    uint32_t refresh_hz;
    float caption, left, right;
    int minWidth, minHeight;
    float ime_x, ime_y;
};

float scale(HWND hwnd) {
    UINT dpi = GetDpiForWindow(hwnd);
    return dpi ? dpi / 96.f : 1.f;
}

bool valid_coord(float v) {
    return v == v && v >= -1e7f && v <= 1e7f;
}

LONG round_px(float v) {
    return (LONG)(v >= 0.f ? v + 0.5f : v - 0.5f);
}

void apply_ime(HWND h, const Local *state) {
    if (!state || !state->has_ime) return;
    HIMC ic = ImmGetContext(h);
    if (!ic) return;
    float s = scale(h);
    COMPOSITIONFORM f = {CFS_POINT, {round_px(state->ime_x * s), round_px(state->ime_y * s)}, {}};
    ImmSetCompositionWindow(ic, &f);
    CANDIDATEFORM c = {0, CFS_CANDIDATEPOS, f.ptCurrentPos, {}};
    ImmSetCandidateWindow(ic, &c);
    ImmReleaseContext(h, ic);
}

void purge_kind(HWND hwnd, uint32_t kind) {
    uint64_t id = (uint64_t)(uintptr_t)hwnd;
    Message **link = &head;
    tail = nullptr;
    while (*link) {
        Message *m = *link;
        if (m->event.window == id && m->event.kind == kind) { *link = m->next; free(m); }
        else { tail = m; link = &m->next; }
    }
}

bool enqueue(HWND hwnd, uint32_t kind, uint64_t key = 0, int x = 0, int y = 0,
             float delta = 0, const WCHAR *text = nullptr, int count = 0, uint32_t context = 0,
             const RECT *client = nullptr) {
    int n = count ? WideCharToMultiByte(CP_UTF8, 0, text, count, nullptr, 0, nullptr, nullptr) : 0;
    if (count && !n) return false;
    RECT r = {};
    if (client) r = *client;
    else GetClientRect(hwnd, &r);
    float s = scale(hwnd);
    uint32_t mods = context | (GetKeyState(VK_SHIFT) < 0 ? 1 : 0) |
                    (GetKeyState(VK_CONTROL) < 0 ? 2 : 0) | (GetKeyState(VK_MENU) < 0 ? 4 : 0);
    if ((kind == KEY_DOWN || kind == KEY_UP) && (GetKeyState(VK_LWIN) < 0 || GetKeyState(VK_RWIN) < 0)) mods |= 16;
    SuiEvent e = { (uint64_t)hwnd, key, kind, mods, x/s, y/s, r.right/s, r.bottom/s, s, delta };
    if ((kind == PAINT_FRAME || kind == POINTER_MOVE) && tail &&
        tail->event.window == e.window && tail->event.kind == kind) {
        tail->event = e;
        return true;
    }
    auto m = (Message *)calloc(1, sizeof(Message) + n);
    if (!m) return false;
    m->event = e;
    m->len = n;
    if (n && WideCharToMultiByte(CP_UTF8, 0, text, count, m->bytes, n, nullptr, nullptr) != n) {
        free(m);
        return false;
    }
    if (tail) tail->next = m;
    else head = m;
    tail = m;
    return true;
}

void pop() {
    auto m = head;
    head = m->next;
    if (!head) tail = nullptr;
    free(m);
}

static int sizingInset(UINT dpi) {
    return GetSystemMetricsForDpi(SM_CYSIZEFRAME, dpi) + GetSystemMetricsForDpi(SM_CXPADDEDBORDER, dpi);
}

static int customTop(HWND h, UINT dpi) {
    // Maximized windows extend the sizing border outside the work area.
    // At normal size only reserve the visible DWM border above our content.
    return IsZoomed(h) ? sizingInset(dpi) : GetSystemMetricsForDpi(SM_CYBORDER, dpi);
}

LRESULT CALLBACK receive(HWND h, UINT msg, WPARAM w, LPARAM l) {
    auto state = (Local *)GetWindowLongPtrW(h, GWLP_USERDATA);
    switch (msg) {
    case WM_NCCREATE: {
        auto data = (Local *)calloc(1, sizeof(Local));
        if (!data) return FALSE;
        SetWindowLongPtrW(h, GWLP_USERDATA, (LONG_PTR)data);
        break;
    }
    case WM_GETMINMAXINFO:
        if (state && (state->minWidth || state->minHeight)) {
            DefWindowProcW(h, msg, w, l);
            auto &p = ((MINMAXINFO *)l)->ptMinTrackSize;
            UINT dpi = GetDpiForWindow(h);
            RECT min = {0, 0, MulDiv(state->minWidth, dpi, 96), MulDiv(state->minHeight, dpi, 96)};
            if (AdjustWindowRectExForDpi(&min, WS_OVERLAPPEDWINDOW, FALSE, 0, dpi)) {
                if (state->caption > 0) min.top = -GetSystemMetricsForDpi(SM_CYBORDER, dpi);
                if (state->minWidth && min.right-min.left > p.x) p.x = min.right-min.left;
                if (state->minHeight && min.bottom-min.top > p.y) p.y = min.bottom-min.top;
            }
            return 0;
        }
        break;
    case WM_NCCALCSIZE:
        if (state && state->caption > 0 && w) {
            // DefWindowProc supplies the standard side and bottom insets.
            auto r = &((NCCALCSIZE_PARAMS *)l)->rgrc[0];
            int top = r->top;
            DefWindowProcW(h, msg, w, l);
            r->top = top + customTop(h, GetDpiForWindow(h));
            return 0;
        }
        break;
    case WM_NCHITTEST:
        if (state && state->caption > 0) {
            POINT pt = {GET_X_LPARAM(l), GET_Y_LPARAM(l)};
            RECT r;
            ScreenToClient(h, &pt);
            GetClientRect(h, &r);
            if (!PtInRect(&r, pt)) return DefWindowProcW(h, msg, w, l);
            UINT dpi = GetDpiForWindow(h);
            int edge = sizingInset(dpi);
            if (pt.y < edge - customTop(h, dpi)) {
                if (pt.x < edge) return HTTOPLEFT;
                if (pt.x >= r.right - edge) return HTTOPRIGHT;
                return HTTOP;
            }
            float k = scale(h);
            if (pt.y < state->caption*k && pt.x >= state->left*k && pt.x < r.right-state->right*k)
                return HTCAPTION;
            return HTCLIENT;
        }
        break;
    case WM_GETOBJECT: {
        auto r = sui_accessibility_get((uint64_t)h, w, l);
        if (r) return (LRESULT)r;
        break;
    }
    case SUI_MSG_ACTIVATE: enqueue(h, ACTIVATE, w); return 0;
    case SUI_MSG_FOCUS_TARGET:
        if (w && GetFocus() == h) enqueue(h, FOCUS_IN, w);
        return 0;
    case WM_NCDESTROY:
        RemovePropW(h, L"SaltyUI.Render.Adaptive");
        sui_accessibility_clear((uint64_t)h);
        SetWindowLongPtrW(h, GWLP_USERDATA, 0);
        free(state);
        break;
    case WM_DESTROY: sui_render_release((uint64_t)h); return 0;
    case WM_CLOSE: enqueue(h, REQUEST_CLOSE); return 0;
    case WM_ERASEBKGND: return 1;
    case WM_SIZE:
        if (w == SIZE_MINIMIZED) purge_kind(h, PAINT_FRAME);
        else InvalidateRect(h, nullptr, FALSE);
        return 0;
    case WM_DPICHANGED: {
        if (l) {
            auto r = (RECT *)l;
            SetWindowPos(h, nullptr, r->left, r->top, r->right - r->left, r->bottom - r->top,
                         SWP_NOZORDER | SWP_NOACTIVATE);
        }
        if (state && state->has_ime) apply_ime(h, state);
        InvalidateRect(h, nullptr, FALSE);
        return 0;
    }
    case WM_FONTCHANGE:
        sui_render_invalidate_text((uint64_t)(uintptr_t)h);
        InvalidateRect(h, nullptr, FALSE);
        return 0;
    case WM_SETTINGCHANGE:
        if (w == SPI_SETCLIENTAREAANIMATION) InvalidateRect(h, nullptr, FALSE);
        if (!w || w == SPI_SETFONTSMOOTHING || w == SPI_SETFONTSMOOTHINGTYPE ||
            w == SPI_SETFONTSMOOTHINGCONTRAST || w == SPI_SETFONTSMOOTHINGORIENTATION ||
            w == SPI_SETNONCLIENTMETRICS || w == SPI_SETHIGHCONTRAST) {
            sui_render_invalidate_text((uint64_t)(uintptr_t)h);
            InvalidateRect(h, nullptr, FALSE);
        }
        break;
    case WM_DISPLAYCHANGE:
        if (state) state->monitor = nullptr;
        InvalidateRect(h, nullptr, FALSE);
        break;
    case WM_PAINT: {
        PAINTSTRUCT ps;
        BeginPaint(h, &ps);
        EndPaint(h, &ps);
        RECT r = {};
        if (!IsIconic(h) && GetClientRect(h, &r) && r.right > 0 && r.bottom > 0)
            enqueue(h, PAINT_FRAME);
        return 0;
    }
    case WM_SETFOCUS:
        sui_accessibility_focus((uint64_t)(uintptr_t)h);
        enqueue(h, FOCUS_IN);
        return 0;
    case WM_KILLFOCUS:
        if (state) {
            state->high = 0;
            if (state->composing) {
                state->composing = false;
                enqueue(h, COMPOSING);
            }
        }
        enqueue(h, FOCUS_OUT);
        return 0;
    case WM_MOUSEMOVE: {
        // An uncaptured move can be the first evidence of a missed release.
        // While captured, queued moves can predate the latest button press.
        if (state && state->buttons && GetCapture() != h && (state->buttons & ~LOWORD(w))) {
            state->buttons = 0;
            enqueue(h, CANCEL_POINTER);
        }
        // Captured moves continue beyond the client edge. Report the transition
        // before the new position, even if Windows delays WM_MOUSELEAVE.
        POINT point = {GET_X_LPARAM(l), GET_Y_LPARAM(l)};
        RECT bounds = {};
        if (GetClientRect(h, &bounds) && state) {
            const bool inside = PtInRect(&bounds, point) != 0;
            if (state->inside && !inside) enqueue(h, POINTER_LEAVE);
            state->inside = inside;
            if (inside && !state->tracking) {
                TRACKMOUSEEVENT t = {sizeof(t), TME_LEAVE, h, 0};
                state->tracking = !!TrackMouseEvent(&t);
            }
        }
        enqueue(h, POINTER_MOVE, 0, point.x, point.y, 0, nullptr, 0, 0, &bounds);
        return 0;
    }
    case WM_MOUSELEAVE:
        if (state) state->tracking = state->inside = false;
        enqueue(h, POINTER_LEAVE); return 0;
    case WM_LBUTTONDOWN: case WM_RBUTTONDOWN: case WM_MBUTTONDOWN: case WM_XBUTTONDOWN:
    case WM_LBUTTONUP: case WM_RBUTTONUP: case WM_MBUTTONUP: case WM_XBUTTONUP: {
        const bool extra = msg == WM_XBUTTONDOWN || msg == WM_XBUTTONUP;
        const bool down = msg == WM_LBUTTONDOWN || msg == WM_RBUTTONDOWN ||
                          msg == WM_MBUTTONDOWN || msg == WM_XBUTTONDOWN;
        uint32_t button;
        if (extra) {
            const WORD x = GET_XBUTTON_WPARAM(w);
            if (x != XBUTTON1 && x != XBUTTON2) break;
            button = x == XBUTTON1 ? 8u : 9u;
        } else if (msg == WM_MBUTTONDOWN || msg == WM_MBUTTONUP) {
            button = 3;
        } else {
            button = msg == WM_LBUTTONDOWN || msg == WM_LBUTTONUP ? 1u : 2u;
        }
        // Store native flags so an uncaptured move can reconcile all five buttons.
        const uint32_t bit = button == 1 ? MK_LBUTTON : button == 2 ? MK_RBUTTON :
                             button == 3 ? MK_MBUTTON : button == 8 ? MK_XBUTTON1 : MK_XBUTTON2;
        if (down) {
            if (state) state->buttons |= bit;
            SetFocus(h);
            if (GetCapture() != h) SetCapture(h);
            // Only secondary presses request outside-menu dismissal and repost.
            enqueue(h, POINTER_DOWN, button, GET_X_LPARAM(l), GET_Y_LPARAM(l),
                    0, nullptr, 0, button == 2 ? 8u : 0u);
        } else {
            enqueue(h, POINTER_UP, button, GET_X_LPARAM(l), GET_Y_LPARAM(l));
            if (state) state->buttons &= ~bit;
            if ((!state || !state->buttons) && GetCapture() == h) ReleaseCapture();
        }
        return extra ? TRUE : 0;
    }
    case WM_CAPTURECHANGED:
        // Balanced release and repeated notifications have no tracked press.
        if ((HWND)l == h || !state || !state->buttons) return 0;
        state->buttons = 0;
        enqueue(h, CANCEL_POINTER);
        return 0;
    case WM_MOUSEWHEEL: {
        POINT p = { GET_X_LPARAM(l), GET_Y_LPARAM(l) };
        ScreenToClient(h, &p);
        enqueue(h, WHEEL, 0, p.x, p.y, GET_WHEEL_DELTA_WPARAM(w) / 120.f);
        return 0;
    }
    case WM_APPCOMMAND:
        if (state && state->mediaKeys) {
            uint64_t key = 0;
            switch (GET_APPCOMMAND_LPARAM(l)) {
            case APPCOMMAND_MEDIA_NEXTTRACK: key = VK_MEDIA_NEXT_TRACK; break;
            case APPCOMMAND_MEDIA_PREVIOUSTRACK: key = VK_MEDIA_PREV_TRACK; break;
            case APPCOMMAND_MEDIA_PLAY_PAUSE: key = VK_MEDIA_PLAY_PAUSE; break;
            case APPCOMMAND_MEDIA_PLAY: key = 0x10000 + APPCOMMAND_MEDIA_PLAY; break;
            case APPCOMMAND_MEDIA_PAUSE: key = 0x10000 + APPCOMMAND_MEDIA_PAUSE; break;
            }
            if (key && enqueue(h, KEY_DOWN, key)) {
                enqueue(h, KEY_UP, key);
                return TRUE;
            }
        }
        break;
    case WM_KEYDOWN: case WM_KEYUP:
    case WM_SYSKEYDOWN: case WM_SYSKEYUP: {
        if (w == VK_PROCESSKEY) return 0;
        const bool sys = msg == WM_SYSKEYDOWN || msg == WM_SYSKEYUP;
        if (sys && (w == VK_F4 || w == VK_SPACE || w == VK_TAB || w == VK_MENU)) break;
        const bool down = msg == WM_KEYDOWN || msg == WM_SYSKEYDOWN;
        const float repeat = down && (l & (1L << 30)) ? 1.0f : 0.0f;
        enqueue(h, down ? KEY_DOWN : KEY_UP, w, 0, 0, repeat, nullptr, 0,
                sys && (l & (1L << 29)) ? 4u : 0u);
        return 0;
    }
    case WM_SYSCHAR:
        if (w == ' ') break;
        return 0;
    case WM_COMMAND: enqueue(h, MENU, LOWORD(w)); return 0;
    case WM_CHAR: {
        if (!state) return 0;
        if (w < 32 || w == 127) { state->high = 0; return 0; }
        if (w >= 0xd800 && w <= 0xdbff) { state->high = (WCHAR)w; return 0; }
        WCHAR pair[2] = {state->high, (WCHAR)w};
        state->high = 0;
        bool two = pair[0] && w >= 0xdc00 && w <= 0xdfff;
        enqueue(h, TEXT_INPUT, 0, 0, 0, 0, pair + !two, two ? 2 : 1);
        return 0;
    }
    case WM_IME_STARTCOMPOSITION:
        if (state) {
            state->high = 0;
            state->composing = true;
        }
        break;
    case WM_IME_COMPOSITION: {
        if (state) state->high = 0;
        const LPARAM allGcs = GCS_COMPREADSTR | GCS_COMPREADATTR | GCS_COMPREADCLAUSE |
                              GCS_COMPSTR | GCS_COMPATTR | GCS_COMPCLAUSE | GCS_CURSORPOS |
                              GCS_DELTASTART | GCS_RESULTREADSTR | GCS_RESULTREADCLAUSE |
                              GCS_RESULTSTR | GCS_RESULTCLAUSE;
        // No GCS flags means cancellation, even without WM_IME_ENDCOMPOSITION.
        if (!(l & allGcs)) {
            if (state) state->composing = false;
            enqueue(h, COMPOSING);
            break;
        }
        // An IME can change the target clause or caret without resending the text.
        const bool preedit = (l & (GCS_COMPSTR | GCS_CURSORPOS | GCS_COMPATTR | GCS_COMPCLAUSE)) != 0;
        HIMC ic = ((l & GCS_RESULTSTR) || preedit) ? ImmGetContext(h) : nullptr;
        bool committed = false;
        bool refreshed = false;
        if (ic) {
            if (l & GCS_RESULTSTR) {
                LONG bytes = ImmGetCompositionStringW(ic, GCS_RESULTSTR, nullptr, 0);
                if (bytes > 0) {
                    auto buf = (WCHAR *)calloc(1, (size_t)bytes + 2);
                    if (buf) {
                        LONG got = ImmGetCompositionStringW(ic, GCS_RESULTSTR, buf, bytes);
                        if (got > 0 && got <= bytes && !(got & 1)) {
                            // A combined result and preedit starts a new composition.
                            // Clear the previous one before delivering the committed text.
                            if (state) state->composing = false;
                            enqueue(h, COMPOSING);
                            committed = enqueue(h, TEXT_INPUT, 0, 0, 0, 0, buf, got / 2);
                        }
                        free(buf);
                    }
                }
            }
            if (preedit) {
                LONG bytes = ImmGetCompositionStringW(ic, GCS_COMPSTR, nullptr, 0);
                if (bytes >= 0) {
                    auto buf = (WCHAR *)calloc(1, (size_t)bytes + 2);
                    if (buf) {
                        LONG got = ImmGetCompositionStringW(ic, GCS_COMPSTR, buf, bytes);
                        if (got >= 0 && got <= bytes && !(got & 1) &&
                            (got > 0 || (!committed && (l & GCS_COMPSTR)))) {
                            if (state) state->composing = got > 0;
                            // Unicode IMM32 positions are in WCHARs. Reject a split surrogate.
                            LONG at = ImmGetCompositionStringW(ic, GCS_CURSORPOS, nullptr, 0);
                            uint64_t key = 0;
                            if (got > 0 && at >= 0 && at <= got / 2) {
                                int prefix = at ? WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, buf, at,
                                                                      nullptr, 0, nullptr, nullptr) : 0;
                                if (!at || prefix) key = (uint64_t)prefix + 1;
                            }
                            refreshed = enqueue(h, COMPOSING, key, 0, 0, 0, buf, got / 2);
                        }
                        free(buf);
                    }
                }
            }
            ImmReleaseContext(h, ic);
        }
        if (!committed && !refreshed && (l & GCS_RESULTSTR) && state && state->composing) {
            state->composing = false;
            enqueue(h, COMPOSING);
        }
        if (committed) {
            // Suppress duplicate WM_IME_CHAR only after queuing the complete result.
            // Leave the default handler available if IMM32 retrieval failed.
            LPARAM rest = l & ~(GCS_RESULTSTR | GCS_RESULTCLAUSE | GCS_RESULTREADSTR | GCS_RESULTREADCLAUSE);
            return rest ? DefWindowProcW(h, msg, w, rest) : 0;
        }
        break;
    }
    case WM_IME_ENDCOMPOSITION:
        if (state) {
            state->high = 0;
            state->composing = false;
        }
        enqueue(h, COMPOSING);
        break;
    case WM_DROPFILES: {
        auto drop = (HDROP)w;
        POINT p = {};
        DragQueryPoint(drop, &p);
        UINT count = DragQueryFileW(drop, 0xffffffff, nullptr, 0);
        for (UINT i=0; i<count; ++i) {
            UINT n = DragQueryFileW(drop, i, nullptr, 0);
            auto path = (WCHAR *)calloc(n+1, sizeof(WCHAR));
            if (path && DragQueryFileW(drop, i, path, n+1))
                enqueue(h, DROP_PATH, 0, p.x, p.y, 0, path, n);
            free(path);
        }
        DragFinish(drop);
        return 0;
    }
    }
    return DefWindowProcW(h, msg, w, l);
}
}

extern "C" int32_t sui_start() {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    ole = SUCCEEDED(OleInitialize(nullptr));
    QueryPerformanceFrequency(&qpcFreq);
    if (!waitTimer) {
        waitTimer = CreateWaitableTimerExW(nullptr, nullptr,
            CREATE_WAITABLE_TIMER_HIGH_RESOLUTION, TIMER_ALL_ACCESS);
    }
    WNDCLASSW wc = {};
    wc.lpfnWndProc = receive;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
    wc.lpszClassName = L"SaltyUI.Window";
    return RegisterClassW(&wc) || GetLastError() == ERROR_CLASS_ALREADY_EXISTS;
}

extern "C" void sui_stop() {
    while (head) pop();
    if (waitTimer) { CloseHandle(waitTimer); waitTimer = nullptr; }
    UnregisterClassW(L"SaltyUI.Window", GetModuleHandleW(nullptr));
    if (ole) OleUninitialize();
    ole = false;
}

extern "C" uint64_t sui_open_config(const char *title, size_t len, int32_t width, int32_t height, uint32_t flags) {
    if (len > 32767 || width <= 0 || height <= 0) return 0;
    auto buf = (WCHAR *)calloc(len+1, sizeof(WCHAR));
    if (!buf) return 0;
    MultiByteToWideChar(CP_UTF8, 0, title, (int)len, buf, (int)len);
    UINT dpi = GetDpiForSystem();
    RECT r = {0, 0, MulDiv(width, dpi, 96), MulDiv(height, dpi, 96)};
    AdjustWindowRectExForDpi(&r, WS_OVERLAPPEDWINDOW, FALSE, 0, dpi);
    HWND hwnd = CreateWindowExW(0, L"SaltyUI.Window", buf, WS_OVERLAPPEDWINDOW,
        CW_USEDEFAULT, CW_USEDEFAULT, r.right-r.left, r.bottom-r.top, nullptr, nullptr,
        GetModuleHandleW(nullptr), nullptr);
    free(buf);
    if (hwnd) {
        UINT actualDpi = GetDpiForWindow(hwnd);
        if (actualDpi && actualDpi != dpi) {
            RECT adjusted = {0, 0, MulDiv(width, actualDpi, 96), MulDiv(height, actualDpi, 96)};
            AdjustWindowRectExForDpi(&adjusted, WS_OVERLAPPEDWINDOW, FALSE, 0, actualDpi);
            SetWindowPos(hwnd, nullptr, 0, 0, adjusted.right - adjusted.left,
                         adjusted.bottom - adjusted.top, SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE);
        }
        if (flags & 1) {
            BOOL instant = TRUE;
            DwmSetWindowAttribute(hwnd, DWMWA_TRANSITIONS_FORCEDISABLED, &instant, sizeof(instant));
        }
        if (flags & 2) SetPropW(hwnd, L"SaltyUI.Render.Adaptive", (HANDLE)1);
        if (flags & 8) {
            auto local = (Local *)GetWindowLongPtrW(hwnd, GWLP_USERDATA);
            if (local) local->mediaKeys = true;
        }
        if (flags & 4) {
            BOOL dark = TRUE;
            // DWMWA_USE_IMMERSIVE_DARK_MODE may be absent from older SDKs.
            DwmSetWindowAttribute(hwnd, 20, &dark, sizeof(dark));
        }
        DragAcceptFiles(hwnd, TRUE);
        ShowWindow(hwnd, SW_SHOWNORMAL);
        InvalidateRect(hwnd, nullptr, FALSE);
    }
    return (uint64_t)hwnd;
}

extern "C" uint64_t sui_open(const char *title, size_t len, int32_t width, int32_t height) {
    return sui_open_config(title, len, width, height, 0);
}

extern "C" void sui_window_minimum(uint64_t hwnd, int32_t width, int32_t height) {
    auto state = (Local *)GetWindowLongPtrW((HWND)hwnd, GWLP_USERDATA);
    if (state) { state->minWidth = width; state->minHeight = height; }
}

extern "C" uint32_t sui_caption(uint64_t hwnd, float height, float left, float right) {
    HWND h = (HWND)hwnd;
    auto state = (Local *)GetWindowLongPtrW(h, GWLP_USERDATA);
    RECT win, client;
    if (!state || !GetWindowRect(h, &win) || !GetClientRect(h, &client)) return 0;
    state->caption = height;
    state->left = left;
    state->right = right;
    UINT dpi = GetDpiForWindow(h);
    int dy = GetSystemMetricsForDpi(SM_CYCAPTION, dpi) + sizingInset(dpi) - customTop(h, dpi);
    if (!SetWindowPos(h, nullptr, 0, 0, win.right-win.left, win.bottom-win.top-dy,
                      SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE)) {
        state->caption = 0;
        return 0;
    }
    InvalidateRect(h, nullptr, FALSE);
    return 1;
}

extern "C" void sui_window_action(uint64_t hwnd, uint32_t action) {
    if (action == 3 || action == 4) return;
    HWND h = (HWND)hwnd;
    WCHAR name[32] = {};
    if (!h || GetWindowThreadProcessId(h, nullptr) != GetCurrentThreadId() ||
        !GetClassNameW(h, name, 32) || lstrcmpW(name, L"SaltyUI.Window") ||
        !GetWindowLongPtrW(h, GWLP_USERDATA)) return;
    if (action == 5) {
        if (!IsWindowVisible(h)) return;
        // Restore directly so a window minimized from maximized retains its placement.
        if (IsIconic(h)) ShowWindow(h, SW_RESTORE);
        if (IsWindowVisible(h) && !IsIconic(h) && GetForegroundWindow() != h &&
            AllowSetForegroundWindow(GetCurrentProcessId())) SetForegroundWindow(h);
        return;
    }
    // Drain local commands before the final focus request in the same turn.
    // Posting here would minimize the target after it was already focused.
    SendMessageW(h, WM_SYSCOMMAND, action == 1 ? SC_MINIMIZE : IsZoomed(h) ? SC_RESTORE : SC_MAXIMIZE, 0);
}

extern "C" void sui_close(uint64_t hwnd) {
    DestroyWindow((HWND)hwnd);
    Message **link = &head;
    tail = nullptr;
    while (*link) {
        Message *m = *link;
        if (m->event.window == hwnd) { *link = m->next; free(m); }
        else { tail = m; link = &m->next; }
    }
}
extern "C" void sui_redraw(uint64_t hwnd) { InvalidateRect((HWND)hwnd, nullptr, FALSE); }
extern "C" uint32_t sui_reduced_motion() {
    BOOL enabled = TRUE;
    return SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, &enabled, 0) && !enabled;
}
extern "C" uint32_t sui_refresh_hz(uint64_t hwnd) {
    HWND h = (HWND)hwnd;
    auto state = (Local *)GetWindowLongPtrW(h, GWLP_USERDATA);
    if (!state) return 0;
    HMONITOR monitor = MonitorFromWindow(h, MONITOR_DEFAULTTONEAREST);
    if (monitor != state->monitor) {
        state->monitor = monitor;
        MONITORINFOEXW info = {};
        info.cbSize = sizeof(info);
        DEVMODEW mode = {};
        mode.dmSize = sizeof(mode);
        state->refresh_hz = GetMonitorInfoW(monitor, &info) &&
            EnumDisplaySettingsW(info.szDevice, ENUM_CURRENT_SETTINGS, &mode) ? mode.dmDisplayFrequency : 0;
    }
    return state->refresh_hz;
}
extern "C" void sui_ime(uint64_t hwnd, float x, float y) {
    HWND h = (HWND)(uintptr_t)hwnd;
    if (!h || GetWindowThreadProcessId(h, nullptr) != GetCurrentThreadId()) return;
    if (!valid_coord(x) || !valid_coord(y)) return;
    auto state = (Local *)GetWindowLongPtrW(h, GWLP_USERDATA);
    if (!state) return;
    state->has_ime = true;
    state->ime_x = x;
    state->ime_y = y;
    apply_ime(h, state);
}

static uint32_t waitEvent(SuiEvent *event, LONGLONG budget) {
    // The budget starts before dispatch. Foreign window procedures may keep
    // posting work without ever producing a SaltyUI event or an empty queue.
    const bool finite = budget >= 0;
    const bool timed = !head && budget > 0;
    LARGE_INTEGER start = {};
    bool precise = timed && qpcFreq.QuadPart > 0 && QueryPerformanceCounter(&start);
    ULONGLONG startMillis = timed && !precise ? GetTickCount64() : 0;
    bool armed = false;
    unsigned dispatched = 0;
    while (!head) {
        MSG msg;
        bool pumped = PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE) != 0;
        if (pumped) {
            if (msg.message == WM_QUIT) {
                if (armed) CancelWaitableTimer(waitTimer);
                return 0;
            }
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        if (head) break;
        // A nonblocking poll may drain a short burst, but must yield to BLOOD.
        if (pumped && (!finite || (!budget && ++dispatched < 64))) continue;
        DWORD timeout = INFINITE;
        if (finite) {
            LONGLONG remaining = budget;
            if (precise) {
                LARGE_INTEGER now;
                QueryPerformanceCounter(&now);
                LONGLONG elapsed = now.QuadPart - start.QuadPart;
                remaining -= elapsed / qpcFreq.QuadPart * 10000000 +
                             elapsed % qpcFreq.QuadPart * 10000000 / qpcFreq.QuadPart;
            } else if (timed) {
                remaining -= (LONGLONG)(GetTickCount64() - startMillis) * 10000;
            }
            if (remaining <= 0) break;
            if (pumped) continue;
            if (!armed && waitTimer) {
                LARGE_INTEGER due;
                due.QuadPart = -remaining;
                armed = SetWaitableTimer(waitTimer, &due, 0, nullptr, nullptr, FALSE) != 0;
            }
            if (!armed) timeout = (DWORD)((remaining + 9999) / 10000);
        }
        DWORD r = MsgWaitForMultipleObjectsEx(armed ? 1 : 0, armed ? &waitTimer : nullptr,
                                              timeout, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
        if (r == WAIT_FAILED) {
            if (armed) CancelWaitableTimer(waitTimer);
            return 0;
        }
        if (r == WAIT_TIMEOUT || (armed && r == WAIT_OBJECT_0)) break;
    }
    if (armed) CancelWaitableTimer(waitTimer);
    if (!head) { *event = {}; event->kind = IDLE; return 1; }
    *event = head->event;
    return 1 + (uint32_t)head->len;
}
extern "C" uint32_t sui_next(SuiEvent *event, uint32_t wait) {
    return waitEvent(event, wait == INFINITE ? -1 : (LONGLONG)wait * 10000);
}
extern "C" uint32_t sui_next_ns(SuiEvent *event, uint32_t ns) {
    return waitEvent(event, ((LONGLONG)ns + 99) / 100);
}
extern "C" void sui_take(char *buf, size_t len) {
    if (!head) return;
    if (head->len && len >= (size_t)head->len) memcpy(buf, head->bytes, head->len);
    pop();
}
