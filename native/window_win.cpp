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

extern "C" void sui_render_release(uint64_t);
extern "C" int64_t sui_accessibility_get(uint64_t, uint64_t, int64_t);
extern "C" void sui_accessibility_clear(uint64_t);

namespace {
struct Message {
    SuiEvent event;
    Message *next;
    int len;
    char bytes[1];
};
// All calls including callbacks run on one STA. A queued event owns its UTF-8 payload.
Message *head, *tail;
bool ole;
struct Local { WCHAR high; bool tracking; float caption, left, right; };

float scale(HWND hwnd) {
    UINT dpi = GetDpiForWindow(hwnd);
    return dpi ? dpi / 96.f : 1.f;
}

void enqueue(HWND hwnd, uint32_t kind, uint64_t key = 0, int x = 0, int y = 0,
             float delta = 0, const WCHAR *text = nullptr, int count = 0) {
    int n = count ? WideCharToMultiByte(CP_UTF8, 0, text, count, nullptr, 0, nullptr, nullptr) : 0;
    RECT r = {};
    GetClientRect(hwnd, &r);
    float s = scale(hwnd);
    uint32_t mods = (GetKeyState(VK_SHIFT) < 0 ? 1 : 0) |
                    (GetKeyState(VK_CONTROL) < 0 ? 2 : 0) | (GetKeyState(VK_MENU) < 0 ? 4 : 0);
    SuiEvent e = { (uint64_t)hwnd, key, kind, mods, x/s, y/s, r.right/s, r.bottom/s, s, delta };
    if ((kind == PAINT_FRAME || kind == POINTER_MOVE) && tail &&
        tail->event.window == e.window && tail->event.kind == kind) {
        tail->event = e;
        return;
    }
    auto m = (Message *)calloc(1, sizeof(Message) + n);
    if (!m) return;
    m->event = e;
    m->len = n;
    if (n) WideCharToMultiByte(CP_UTF8, 0, text, count, m->bytes, n, nullptr, nullptr);
    if (tail) tail->next = m;
    else head = m;
    tail = m;
}

void pop() {
    auto m = head;
    head = m->next;
    if (!head) tail = nullptr;
    free(m);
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
    case WM_NCCALCSIZE:
        if (state && state->caption > 0 && w) {
            // Keep the regular sizing frame and maximized work area. Only
            // the system caption height is returned to the client.
            auto r = &((NCCALCSIZE_PARAMS *)l)->rgrc[0];
            int top = r->top;
            DefWindowProcW(h, msg, w, l);
            UINT dpi = GetDpiForWindow(h);
            r->top = top + GetSystemMetricsForDpi(SM_CYSIZEFRAME, dpi) +
                            GetSystemMetricsForDpi(SM_CXPADDEDBORDER, dpi);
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
    case WM_APP + 51: enqueue(h, ACTIVATE, w); return 0;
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
        if (w != SIZE_MINIMIZED) InvalidateRect(h, nullptr, FALSE);
        return 0;
    case WM_DPICHANGED: {
        auto r = (RECT *)l;
        SetWindowPos(h, nullptr, r->left, r->top, r->right-r->left, r->bottom-r->top,
                     SWP_NOZORDER | SWP_NOACTIVATE);
        InvalidateRect(h, nullptr, FALSE);
        return 0;
    }
    case WM_PAINT: {
        PAINTSTRUCT ps;
        BeginPaint(h, &ps);
        EndPaint(h, &ps);
        if (!IsIconic(h)) enqueue(h, PAINT_FRAME);
        return 0;
    }
    case WM_SETFOCUS: enqueue(h, FOCUS_IN); return 0;
    case WM_KILLFOCUS:
        if (state) state->high = 0;
        enqueue(h, FOCUS_OUT);
        return 0;
    case WM_MOUSEMOVE:
        if (state && !state->tracking) {
            TRACKMOUSEEVENT t = {sizeof(t), TME_LEAVE, h, 0};
            state->tracking = !!TrackMouseEvent(&t);
        }
        enqueue(h, POINTER_MOVE, 0, GET_X_LPARAM(l), GET_Y_LPARAM(l)); return 0;
    case WM_MOUSELEAVE:
        if (state) state->tracking = false;
        enqueue(h, POINTER_LEAVE); return 0;
    case WM_LBUTTONDOWN: case WM_RBUTTONDOWN:
        SetFocus(h); SetCapture(h);
        enqueue(h, POINTER_DOWN, msg == WM_LBUTTONDOWN ? 1 : 2, GET_X_LPARAM(l), GET_Y_LPARAM(l));
        return 0;
    case WM_LBUTTONUP: case WM_RBUTTONUP:
        enqueue(h, POINTER_UP, msg == WM_LBUTTONUP ? 1 : 2, GET_X_LPARAM(l), GET_Y_LPARAM(l));
        if (GetCapture() == h) ReleaseCapture();
        return 0;
    case WM_CAPTURECHANGED: enqueue(h, CANCEL_POINTER); return 0;
    case WM_MOUSEWHEEL: {
        POINT p = { GET_X_LPARAM(l), GET_Y_LPARAM(l) };
        ScreenToClient(h, &p);
        enqueue(h, WHEEL, 0, p.x, p.y, GET_WHEEL_DELTA_WPARAM(w) / 120.f);
        return 0;
    }
    case WM_KEYDOWN: case WM_KEYUP:
        enqueue(h, msg == WM_KEYDOWN ? KEY_DOWN : KEY_UP, w); return 0;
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
    case WM_IME_COMPOSITION:
        // No GCS flags means cancellation, even without WM_IME_ENDCOMPOSITION.
        if (!(l & (GCS_COMPREADSTR | GCS_COMPREADATTR | GCS_COMPREADCLAUSE |
                   GCS_COMPSTR | GCS_COMPATTR | GCS_COMPCLAUSE | GCS_CURSORPOS |
                   GCS_DELTASTART | GCS_RESULTREADSTR | GCS_RESULTREADCLAUSE |
                   GCS_RESULTSTR | GCS_RESULTCLAUSE))) {
            enqueue(h, COMPOSING);
        } else if (l & GCS_COMPSTR) {
            HIMC ic = ImmGetContext(h);
            if (ic) {
                LONG bytes = ImmGetCompositionStringW(ic, GCS_COMPSTR, nullptr, 0);
                if (bytes >= 0) {
                    auto buf = (WCHAR *)calloc(1, bytes + 2);
                    if (buf) {
                        LONG got = ImmGetCompositionStringW(ic, GCS_COMPSTR, buf, bytes);
                        if (got >= 0) enqueue(h, COMPOSING, 0, 0, 0, 0, buf, got/2);
                        free(buf);
                    }
                }
                ImmReleaseContext(h, ic);
            }
        }
        break; // DefWindowProc sends the committed result through WM_CHAR.
    case WM_IME_ENDCOMPOSITION: enqueue(h, COMPOSING); break;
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
    WNDCLASSW wc = {};
    wc.lpfnWndProc = receive;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
    wc.lpszClassName = L"SaltyUI.Window";
    return RegisterClassW(&wc) || GetLastError() == ERROR_CLASS_ALREADY_EXISTS;
}

extern "C" void sui_stop() {
    while (head) pop();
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
        if (flags & 1) {
            BOOL instant = TRUE;
            DwmSetWindowAttribute(hwnd, DWMWA_TRANSITIONS_FORCEDISABLED, &instant, sizeof(instant));
        }
        if (flags & 2) SetPropW(hwnd, L"SaltyUI.Render.Adaptive", (HANDLE)1);
        DragAcceptFiles(hwnd, TRUE);
        ShowWindow(hwnd, SW_SHOWNORMAL);
        UpdateWindow(hwnd);
    }
    return (uint64_t)hwnd;
}

extern "C" uint64_t sui_open(const char *title, size_t len, int32_t width, int32_t height) {
    return sui_open_config(title, len, width, height, 0);
}

extern "C" uint32_t sui_caption(uint64_t hwnd, float height, float left, float right) {
    HWND h = (HWND)hwnd;
    auto state = (Local *)GetWindowLongPtrW(h, GWLP_USERDATA);
    RECT win, client;
    if (!state || !GetWindowRect(h, &win) || !GetClientRect(h, &client)) return 0;
    state->caption = height;
    state->left = left;
    state->right = right;
    int dy = GetSystemMetricsForDpi(SM_CYCAPTION, GetDpiForWindow(h));
    if (!SetWindowPos(h, nullptr, 0, 0, win.right-win.left, win.bottom-win.top-dy,
                      SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE)) {
        state->caption = 0;
        return 0;
    }
    InvalidateRect(h, nullptr, FALSE);
    return 1;
}

extern "C" void sui_window_action(uint64_t hwnd, uint32_t action) {
    HWND h = (HWND)hwnd;
    PostMessageW(h, WM_SYSCOMMAND, action == 1 ? SC_MINIMIZE : IsZoomed(h) ? SC_RESTORE : SC_MAXIMIZE, 0);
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
extern "C" void sui_ime(uint64_t hwnd, float x, float y) {
    HWND h = (HWND)hwnd;
    HIMC ic = ImmGetContext(h);
    if (!ic) return;
    float s = scale(h);
    COMPOSITIONFORM f = {CFS_POINT, {(LONG)(x*s), (LONG)(y*s)}, {}};
    ImmSetCompositionWindow(ic, &f);
    CANDIDATEFORM c = {0, CFS_CANDIDATEPOS, f.ptCurrentPos, {}};
    ImmSetCandidateWindow(ic, &c);
    ImmReleaseContext(h, ic);
}

extern "C" uint32_t sui_next(SuiEvent *event, uint32_t wait) {
    MSG msg;
    while (!head) {
        if (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
            if (msg.message == WM_QUIT) return 0;
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        } else if (!head) {
            DWORD r = MsgWaitForMultipleObjectsEx(0, nullptr, wait, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
            if (r == WAIT_FAILED) return 0;
            if (r == WAIT_TIMEOUT) { *event = {}; event->kind = IDLE; return 1; }
        }
    }
    *event = head->event;
    return 1 + (uint32_t)head->len;
}
extern "C" void sui_take(char *buf, size_t len) {
    if (!head) return;
    if (head->len && len >= (size_t)head->len) memcpy(buf, head->bytes, head->len);
    pop();
}
