// Win32 graphics ABI. The scene, command order and lifetime policy live in render.blood.
// One Direct2D context is attached to each HWND and released by WM_DESTROY.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <d2d1.h>
#include <dwrite_3.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
#include "window.h"

extern "C" void sui_premium_reset_bitmaps(uint64_t hwnd);
extern "C" void sui_premium_release(uint64_t hwnd);

namespace {
constexpr WCHAR key[] = L"SaltyUI.Render.Direct2D.v1";
constexpr size_t labelSlots = 256;

template<class T> void drop(T *&p) {
    if (p) { p->Release(); p = nullptr; }
}

struct TextFormat {
    float size;
    uint32_t weight;
    IDWriteTextFormat *font;
};

// Cache shaped short labels independently of their origin and brush.
// Hash chains index a shared LRU pool. A crowded bucket can use free slots
// anywhere in the pool, even when many labels share the same dimensions.
struct Label {
    IDWriteTextLayout *layout;
    Label *next;
    uint64_t stamp;
    uint32_t hash, weight, length;
    float w, h, size, tracking;
    bool explicitTracking;
    char key[96];
};

struct Contour {
    ID2D1PathGeometry *path;
    size_t length;
    char key[256];
};

struct Surface {
    ID2D1Factory *d2d;
    IDWriteFactory *write;
    ID2D1HwndRenderTarget *target;
    ID2D1SolidColorBrush *brush;
    ID2D1StrokeStyle *roundStroke;
    Contour contours[128];
    TextFormat formats[16];
    Label labels[labelSlots];
    Label *buckets[labelSlots];
    size_t labelCount;
    uint64_t labelClock;
    uint64_t frameId;
    uint64_t textFrame;
    ID2D1Bitmap *backdrop;
    uint64_t backdropFrame, imageRevision, unstableImageFrame;
    unsigned next;
    unsigned depth;
    ID2D1Layer *layers[3];
    unsigned layerDepth;
    unsigned skippedLayers;
    unsigned scaledLayers;
    bool firstSoftwareFrame;
    bool requestHardware;
    bool drawing;
    bool error;
    bool staleText;
};

struct Metrics {
    float width, height, baseline;
};

struct Wide {
    WCHAR stackText[256];
    WCHAR *ptr;
    UINT32 len;

    Wide(const char *bytes, size_t n) : ptr(stackText), len(0) {
        if (!n) { stackText[0] = 0; return; }
        if (!bytes || n > INT_MAX) { ptr = nullptr; return; }
        int cap = 256;
        if (n > 256) {
            cap = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, bytes, (int)n, nullptr, 0);
            ptr = cap ? (WCHAR *)HeapAlloc(GetProcessHeap(), 0, (size_t)cap * sizeof(WCHAR)) : nullptr;
            if (!ptr) return;
        }
        len = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, bytes, (int)n, ptr, cap);
        if (!len) { clear(); ptr = nullptr; }
    }
    void clear() { if (ptr && ptr != stackText) HeapFree(GetProcessHeap(), 0, ptr); }
    ~Wide() { clear(); }
};

D2D1_COLOR_F rgba(uint32_t color) {
    return D2D1::ColorF(color >> 8, (color & 255) / 255.0f);
}

// The owning thread submits a display list synchronously. Borrow the
// active target for that draw only, avoiding a window lookup per primitive.
thread_local uint64_t activeWindow;
thread_local Surface *activeSurface;

Surface *surface(uint64_t hwnd) {
    if (activeSurface && activeWindow == hwnd) return activeSurface;
    return (Surface *)GetPropW((HWND)(uintptr_t)hwnd, key);
}

void clearTextCache(Surface *s) {
    if (!s) return;
    drop(s->backdrop);
    for (auto &slot : s->labels) { drop(slot.layout); slot = {}; }
    memset(s->buckets, 0, sizeof(s->buckets));
    s->labelCount = 0;
    for (auto &slot : s->formats) { drop(slot.font); slot = {}; }
    s->labelClock = 0;
    s->next = 0;
}

void clearVectorCache(Surface *s) {
    drop(s->backdrop);
    for (auto &layer : s->layers) drop(layer);
    s->layerDepth = 0;
    for (auto &slot : s->contours) drop(slot.path);
    drop(s->roundStroke);
}

void destroy(Surface *s) {
    if (!s) return;
    clearVectorCache(s);
    drop(s->brush);
    drop(s->target);
    clearTextCache(s);
    drop(s->write);
    drop(s->d2d);
    HeapFree(GetProcessHeap(), 0, s);
}

bool create_write(IDWriteFactory **factory) {
    return SUCCEEDED(DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED, __uuidof(IDWriteFactory),
                                        reinterpret_cast<IUnknown **>(factory)));
}

IDWriteFactory *sharedWriteFactory = nullptr;

IDWriteFactory *shared_write() {
    auto *factory = (IDWriteFactory *)InterlockedCompareExchangePointer(
        reinterpret_cast<PVOID volatile *>(&sharedWriteFactory), nullptr, nullptr);
    if (factory) return factory;
    IDWriteFactory *created = nullptr;
    if (!create_write(&created)) return nullptr;
    auto *prev = (IDWriteFactory *)InterlockedCompareExchangePointer(
        reinterpret_cast<PVOID volatile *>(&sharedWriteFactory), created, nullptr);
    if (prev) {
        created->Release();
        return prev;
    }
    return created;
}

// Selected on the UI thread before first measurement. No system font registration.
// The private collection and factory remain available for the lifetime of the process.
struct PrivateFace {
    IDWriteFontCollection2 *collection;
    IDWriteRenderingParams3 *params;
    WCHAR family[256];
    float tracking, displayAt, displayEm;
};
PrivateFace face = {};
bool fontsInUse = false;

extern "C" uint32_t sui_render_install_font(const char *path, size_t n, float tracking, float at, float em) {
    if (fontsInUse || face.collection || !path || !n || n >= 32768 || memchr(path,0,n) ||
        !isfinite(tracking) || !isfinite(at) || !isfinite(em) || at < 0) return 0;
    WCHAR local[32768], absolute[32768];
    int len = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, (int)n, local, 32767);
    if (!len) return 0;
    local[len] = 0;
    DWORD count = GetFullPathNameW(local, 32768, absolute, nullptr);
    if (!count || count >= 32768) return 0;
    auto *write = shared_write();
    IDWriteFactory6 *factory = nullptr;
    IDWriteFontSetBuilder2 *builder = nullptr;
    IDWriteFontSet *set = nullptr;
    IDWriteFontCollection2 *collection = nullptr;
    IDWriteFontFamily2 *family = nullptr;
    IDWriteLocalizedStrings *names = nullptr;
    bool ok = write && SUCCEEDED(write->QueryInterface(IID_PPV_ARGS(&factory))) &&
        SUCCEEDED(factory->CreateFontSetBuilder(&builder)) &&
        SUCCEEDED(builder->AddFontFile(absolute)) &&
        SUCCEEDED(builder->CreateFontSet(&set)) &&
        SUCCEEDED(factory->CreateFontCollectionFromFontSet(set, DWRITE_FONT_FAMILY_MODEL_TYPOGRAPHIC, &collection)) &&
        collection->GetFontFamilyCount() &&
        SUCCEEDED(collection->GetFontFamily(0, &family)) &&
        SUCCEEDED(family->GetFamilyNames(&names)) &&
        SUCCEEDED(names->GetString(0, face.family, 256));
    if (ok) factory->CreateCustomRenderingParams(2.2f,0,0,0,DWRITE_PIXEL_GEOMETRY_FLAT,
        DWRITE_RENDERING_MODE1_NATURAL_SYMMETRIC,DWRITE_GRID_FIT_MODE_DISABLED,&face.params);
    drop(names); drop(family); drop(set); drop(builder); drop(factory);
    if (!ok) { drop(collection); return 0; }
    face.collection = collection;
    face.tracking = tracking;
    face.displayAt = at;
    face.displayEm = em;
    return 1;
}

// Keep the full descriptor in both caches. Resolve it only at the OS boundary.
const WCHAR *systemFamily(uint32_t weight) {
    switch (weight & 0xfffff000u) {
        case 0x53551000u: return L"Georgia";
        case 0x53552000u: return L"Consolas";
        default: return nullptr;
    }
}

// DirectWrite defaults to LTR even for paragraphs starting in Hebrew or
// Arabic. Ask Windows for the first strong direction, skipping neutrals.
bool rightToLeft(const Wide &value) {
    for (UINT32 i = 0; i < value.len; ++i) {
        WCHAR c = value.ptr[i];
        if ((c >= L'A' && c <= L'Z') || (c >= L'a' && c <= L'z')) return false;
        if (c < 128) continue;
        WORD type[2] = {};
        int units = IS_HIGH_SURROGATE(c) && i + 1 < value.len ? 2 : 1;
        if (GetStringTypeW(CT_CTYPE2, value.ptr + i, units, type)) {
            if (type[0] == C2_RIGHTTOLEFT) return true;
            if (type[0] == C2_LEFTTORIGHT) return false;
        }
        i += units - 1;
    }
    return false;
}

void alignRTL(IDWriteTextLayout *layout) {
    layout->SetReadingDirection(DWRITE_READING_DIRECTION_RIGHT_TO_LEFT);
    // BLOOD supplies the physical left origin. Trailing alignment excludes
    // spaces, putting an RTL wrap's last caret outside the clip.
    DWRITE_TEXT_METRICS line;
    if (SUCCEEDED(layout->GetMetrics(&line)) && line.lineCount == 1 &&
        line.widthIncludingTrailingWhitespace > 0 && line.widthIncludingTrailingWhitespace <= layout->GetMaxWidth())
        layout->SetMaxWidth(line.widthIncludingTrailingWhitespace);
    else layout->SetTextAlignment(DWRITE_TEXT_ALIGNMENT_TRAILING);
}

void applyFace(IDWriteTextLayout *layout, float size, uint32_t weight) {
    if (!face.collection || systemFamily(weight)) return;
    IDWriteTextLayout4 *variable = nullptr;
    if (FAILED(layout->QueryInterface(IID_PPV_ARGS(&variable)))) return;
    DWRITE_TEXT_RANGE all = {0, UINT32_MAX};
    DWRITE_FONT_AXIS_VALUE axes[] = {
        {DWRITE_FONT_AXIS_TAG_WEIGHT, (float)weight},
        {DWRITE_FONT_AXIS_TAG_OPTICAL_SIZE, size}
    };
    // Plain installations use the font's design default. Configured display
    // faces keep their size-dependent optical axis and spacing.
    bool display = face.tracking != 0 || face.displayAt != 0 || face.displayEm != 0;
    if (!display) variable->SetAutomaticFontAxes(DWRITE_AUTOMATIC_FONT_AXES_NONE);
    variable->SetFontAxisValues(axes, display ? 2 : 1, all);
    float delta = face.displayAt > 0 && size >= face.displayAt ? size * face.displayEm : face.tracking;
    if (delta != 0) variable->SetCharacterSpacing(0, delta, 0, all);
    drop(variable);
}

uint32_t hashBytes(const char *bytes, size_t n) {
    uint32_t hash = 2166136261u;
    for (size_t i = 0; i < n; ++i) hash = (hash ^ (uint8_t)bytes[i]) * 16777619u;
    return hash;
}

uint32_t hashLabel(const char *bytes, size_t n, uint32_t weight, float size, float w, float h) {
    uint32_t hash = hashBytes(bytes, n);
    uint32_t parts[4] = { weight, 0, 0, 0 };
    memcpy(&parts[1], &size, sizeof(float));
    memcpy(&parts[2], &w, sizeof(float));
    memcpy(&parts[3], &h, sizeof(float));
    for (uint32_t v : parts) {
        hash = (hash ^ (v & 255u)) * 16777619u;
        hash = (hash ^ ((v >> 8) & 255u)) * 16777619u;
        hash = (hash ^ ((v >> 16) & 255u)) * 16777619u;
        hash = (hash ^ ((v >> 24) & 255u)) * 16777619u;
    }
    return hash ^ (hash >> 16);
}

Label *cacheLabel(Surface *s, uint32_t hash) {
    Label *slot;
    if (s->labelCount < labelSlots) {
        slot = &s->labels[s->labelCount++];
    } else {
        slot = s->labels;
        for (auto &other : s->labels)
            if (other.stamp < slot->stamp) slot = &other;
        Label **link = &s->buckets[slot->hash % labelSlots];
        while (*link != slot) link = &(*link)->next;
        *link = slot->next;
        drop(slot->layout);
    }
    slot->hash = hash;
    auto &head = s->buckets[hash % labelSlots];
    slot->next = head;
    head = slot;
    return slot;
}

// A software-first window owns one reference to a pending target. The worker
// owns the second. It never calls BLOOD, accesses the live scene, or paints.
// Publishing is one-way. A closed window marks cancellation and drops its
// reference without waiting on a driver that may wait for the window thread.
struct Upgrade {
    LONG refs, complete, cancelled;
    HWND win;
    D2D1_SIZE_U size;
    ID2D1Factory *factory;
    ID2D1HwndRenderTarget *target;
    ID2D1SolidColorBrush *brush;
    Upgrade *nextInFlight;
    // Identity only. Never dereference the UI thread's surface on this worker.
    HANDLE retrySurface;
};

SRWLOCK upgradeLock = SRWLOCK_INIT;
Upgrade *inFlightHead = nullptr;

bool beginInFlight(Upgrade *p) {
    AcquireSRWLockExclusive(&upgradeLock);
    for (Upgrade *it = inFlightHead; it; it = it->nextInFlight) {
        if (it->win == p->win) {
            // The replacement software surface cannot start a second worker
            // until this one drains. Arrange a wake even if its scene is idle.
            it->retrySurface = GetPropW(p->win, key);
            ReleaseSRWLockExclusive(&upgradeLock);
            return false;
        }
    }
    p->nextInFlight = inFlightHead;
    inFlightHead = p;
    ReleaseSRWLockExclusive(&upgradeLock);
    return true;
}

void endInFlight(Upgrade *p) {
    AcquireSRWLockExclusive(&upgradeLock);
    Upgrade **link = &inFlightHead;
    while (*link) {
        if (*link == p) {
            *link = p->nextInFlight;
            p->nextInFlight = nullptr;
            break;
        }
        link = &(*link)->nextInFlight;
    }
    ReleaseSRWLockExclusive(&upgradeLock);
    if (p->retrySurface && GetPropW(p->win, key) == p->retrySurface)
        InvalidateRect(p->win, nullptr, FALSE);
}

void releaseUpgrade(Upgrade *p) {
    if (!p || InterlockedDecrement(&p->refs)) return;
    drop(p->brush);
    drop(p->target);
    drop(p->factory);
    HeapFree(GetProcessHeap(), 0, p);
}

void cancelUpgrade(HWND win) {
    auto p = (Upgrade *)RemovePropW(win, L"SaltyUI.Render.Pending");
    if (!p) return;
    InterlockedExchange(&p->cancelled, 1);
    releaseUpgrade(p);
}

bool isCancelled(Upgrade *p) {
    return InterlockedCompareExchange(&p->cancelled, 0, 0) != 0;
}

DWORD WINAPI prepare(void *data) {
    auto p = (Upgrade *)data;
    HRESULT com = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    const bool comInit = SUCCEEDED(com);
    const bool comReady = comInit || com == RPC_E_CHANGED_MODE;
    if (comReady && !isCancelled(p) && IsWindow(p->win) &&
        SUCCEEDED(D2D1CreateFactory(D2D1_FACTORY_TYPE_MULTI_THREADED, &p->factory)) &&
        !isCancelled(p) && IsWindow(p->win) &&
        SUCCEEDED(p->factory->CreateHwndRenderTarget(
            D2D1::RenderTargetProperties(D2D1_RENDER_TARGET_TYPE_HARDWARE),
            D2D1::HwndRenderTargetProperties(p->win, p->size), &p->target)) &&
        !isCancelled(p)) {
        p->target->CreateSolidColorBrush(D2D1::ColorF(0u), &p->brush);
    }
    if (isCancelled(p)) {
        drop(p->brush);
        drop(p->target);
        drop(p->factory);
    }
    endInFlight(p);
    InterlockedExchange(&p->complete, 1);
    if (!isCancelled(p) && GetPropW(p->win, L"SaltyUI.Render.Pending") == p) {
        InvalidateRect(p->win, nullptr, FALSE);
    }
    releaseUpgrade(p);
    if (comInit) CoUninitialize();
    return 0;
}

// Only an outstanding worker needs another attempt. A failed driver or
// allocation must leave a usable software surface without a busy retry loop.
bool prepareHardware(HWND win, D2D1_SIZE_U size) {
    if (GetPropW(win, L"SaltyUI.Render.Pending")) return true;
    auto p = (Upgrade *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(Upgrade));
    if (!p) return true;
    p->win = win;
    p->size = size;
    p->refs = 2;
    if (!beginInFlight(p)) {
        HeapFree(GetProcessHeap(), 0, p);
        return false;
    }
    if (SetPropW(win, L"SaltyUI.Render.Pending", p)) {
        if (QueueUserWorkItem(prepare, p, WT_EXECUTEDEFAULT)) return true;
        RemovePropW(win, L"SaltyUI.Render.Pending");
    }
    endInFlight(p);
    HeapFree(GetProcessHeap(), 0, p);
    return true;
}

// Exchange resources only between frames after verifying the hardware target
// matches the current pixel size and DPI. Retain the DirectWrite and WIC factories.
void applyHardware(HWND win, Surface *s, D2D1_SIZE_U size, float dpi) {
    auto p = (Upgrade *)GetPropW(win, L"SaltyUI.Render.Pending");
    if (!p || !InterlockedCompareExchange(&p->complete, 0, 0)) return;
    RemovePropW(win, L"SaltyUI.Render.Pending");
    if (p->brush && p->target && p->factory) {
        auto current = p->target->GetPixelSize();
        bool sized = (current.width == size.width && current.height == size.height) ||
                     SUCCEEDED(p->target->Resize(size));
        if (sized) {
            p->target->SetDpi(dpi, dpi);
            sui_premium_reset_bitmaps((uint64_t)(uintptr_t)win);
            clearVectorCache(s);
            drop(s->brush);
            drop(s->target);
            drop(s->d2d);
            s->d2d = p->factory; p->factory = nullptr;
            s->target = p->target; p->target = nullptr;
            s->brush = p->brush; p->brush = nullptr;
            SetPropW(win, L"SaltyUI.Render.Upgraded", (HANDLE)1);
        }
    }
    releaseUpgrade(p);
}

Surface *create(HWND win, D2D1_SIZE_U size) {
    auto s = (Surface *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(Surface));
    if (!s) return nullptr;
    WCHAR mode[16] = {};
    DWORD length = GetEnvironmentVariableW(L"SALTY_D2D", mode, 16);
    s->requestHardware = (length == 0 && GetPropW(win, L"SaltyUI.Render.Adaptive")) ||
                         (length == 8 && lstrcmpW(mode, L"adaptive") == 0);
    auto type = s->requestHardware || (length == 8 && lstrcmpW(mode, L"software") == 0)
        ? D2D1_RENDER_TARGET_TYPE_SOFTWARE : D2D1_RENDER_TARGET_TYPE_DEFAULT;
    if (FAILED(D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, &s->d2d)) ||
        !create_write(&s->write) ||
        FAILED(s->d2d->CreateHwndRenderTarget(D2D1::RenderTargetProperties(type),
                                              D2D1::HwndRenderTargetProperties(win, size), &s->target)) ||
        FAILED(s->target->CreateSolidColorBrush(D2D1::ColorF(0u), &s->brush)) ||
        !SetPropW(win, key, s)) {
        destroy(s);
        return nullptr;
    }
    s->firstSoftwareFrame = type == D2D1_RENDER_TARGET_TYPE_SOFTWARE;
    return s;
}

// Rapidly reopened software targets sometimes remain blank despite a successful
// EndDraw. Request one later presentation, then go idle.
constexpr UINT_PTR firstFrameTimer = 0x534649;
void CALLBACK repaintAfterShow(HWND win, UINT, UINT_PTR timer, DWORD) {
    KillTimer(win, timer);
    if (surface((uint64_t)(uintptr_t)win) && !IsIconic(win)) InvalidateRect(win, nullptr, FALSE);
}

IDWriteTextFormat *make_font(IDWriteFactory *write, float size, uint32_t weight) {
    IDWriteTextFormat *font = nullptr;
    if (!isfinite(size) || !(size > 0)) return nullptr;
    auto named = systemFamily(weight);
    if (named) weight &= 0xfffu;
    if (weight < 1 || weight > 999) weight = 400;
    fontsInUse = true;
    auto family = named ? named : (face.collection ? face.family : L"Segoe UI");
    if (FAILED(write->CreateTextFormat(family, named ? nullptr : face.collection, (DWRITE_FONT_WEIGHT)weight,
                DWRITE_FONT_STYLE_NORMAL, DWRITE_FONT_STRETCH_NORMAL, size, L"", &font))) return nullptr;
    if (FAILED(font->SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP)) ||
        FAILED(font->SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER))) drop(font);
    return font;
}

IDWriteTextFormat *get_font(Surface *s, float size, uint32_t weight) {
    if (!isfinite(size) || !(size > 0)) return nullptr;
    for (auto &slot : s->formats)
        if (slot.font && slot.size == size && slot.weight == weight) return slot.font;
    auto &slot = s->formats[s->next++ % 16];
    drop(slot.font);
    slot = {size, weight, make_font(s->write, size, weight)};
    return slot.font;
}

struct Measure {
    IDWriteFactory *write = nullptr;
    IDWriteTextFormat *font = nullptr;
    IDWriteTextLayout *layout = nullptr;
    Measure(const Wide &value, float size, uint32_t weight, float w = 1000000.f, float h = 1000000.f,
            bool centered = false) {
        if (!value.ptr) return;
        write = shared_write();
        if (!write) return;
        font = make_font(write, size, weight);
        if (!font) return;
        if (FAILED(write->CreateTextLayout(value.ptr, value.len, font, w, h, &layout))) return;
        applyFace(layout, size, weight);
        if (rightToLeft(value)) alignRTL(layout);
        if (!centered && FAILED(layout->SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_NEAR))) drop(layout);
    }
    ~Measure() { drop(layout); drop(font); }
};

bool caretPosition(IDWriteTextLayout *layout, UINT32 at, UINT32 length, float w, SuiCaret &caret) {
    DWRITE_HIT_TEST_METRICS hit = {};
    if (FAILED(layout->HitTestTextPosition(at, FALSE, &caret.x, &caret.y, &hit))) return false;
    // At an embedded run's start the following glyph's leading edge can
    // be the weak caret. Use the enclosing run's trailing edge instead.
    if (at && at < length && hit.bidiLevel && hit.textPosition == at) {
        DWRITE_HIT_TEST_METRICS prior = {};
        FLOAT x, y;
        if (SUCCEEDED(layout->HitTestTextPosition(at - 1, TRUE, &x, &y, &prior)) &&
            prior.textPosition + prior.length == at && prior.top == hit.top &&
            prior.bidiLevel < hit.bidiLevel) caret.x = x;
    } else if (at && at == length) {
        // A final embedded run has no following glyph. If the first caret
        // is at an outer edge, the primary end is the other outer edge.
        DWRITE_TEXT_METRICS line;
        DWRITE_HIT_TEST_METRICS first = {};
        FLOAT start, y;
        if (SUCCEEDED(layout->GetMetrics(&line)) && line.lineCount == 1 && line.maxBidiReorderingDepth > 1 &&
            SUCCEEDED(layout->HitTestTextPosition(0, FALSE, &start, &y, &first))) {
            float right = line.left + line.widthIncludingTrailingWhitespace;
            if (fabsf(start - line.left) < 0.01f) caret.x = right;
            else if (fabsf(start - right) < 0.01f) caret.x = line.left;
        }
    }
    if (w >= 1.f && caret.x > w - 1.f && caret.x <= w) caret.x = w - 1.f;
    caret.height = hit.height;
    return true;
}

struct EndTarget {
    ID2D1HwndRenderTarget *raw;
    HRESULT hr;
    HRESULT EndDraw() { hr = raw->EndDraw(); return hr; }
};

struct EndScope {
    EndTarget end;
    EndTarget *target;
    explicit EndScope(ID2D1HwndRenderTarget *t) : end{t, S_OK}, target(&end) {}
};
}

extern "C" void sui_render_invalidate_text(uint64_t hwnd) {
    Surface *s = surface(hwnd);
    if (!s) return;
    if (s->drawing) {
        s->staleText = true;
        return;
    }
    clearTextCache(s);
}

extern "C" void sui_render_release(uint64_t hwnd) {
    if (activeWindow == hwnd) activeSurface = nullptr;
    HWND win = (HWND)(uintptr_t)hwnd;
    cancelUpgrade(win);
    RemovePropW(win, L"SaltyUI.Render.Upgraded");
    sui_premium_release(hwnd);
    KillTimer(win, firstFrameTimer);
    destroy((Surface *)RemovePropW(win, key));
}

extern "C" uint32_t sui_render_begin(uint64_t hwnd, uint32_t bg) {
    HWND win = (HWND)(uintptr_t)hwnd;
    RECT r;
    if (!win || !IsWindow(win) || GetWindowThreadProcessId(win, nullptr) != GetCurrentThreadId() ||
        !GetClientRect(win, &r)) return 0;
    if (IsIconic(win) || r.right <= 0 || r.bottom <= 0) return 2;
    auto size = D2D1::SizeU((UINT32)r.right, (UINT32)r.bottom);
    const float dpi = (float)GetDpiForWindow(win);
    Surface *s = surface(hwnd);
    if (!s) s = create(win, size);
    if (!s || s->drawing) return 0;
    if (s->staleText) {
        s->staleText = false;
        clearTextCache(s);
    }
    applyHardware(win, s, size, dpi);
    auto current = s->target->GetPixelSize();
    if (current.width != size.width || current.height != size.height) {
        HRESULT hr = s->target->Resize(size);
        if (FAILED(hr)) {
            sui_render_release(hwnd);
            if (hr != D2DERR_RECREATE_TARGET) return 0;
            s = create(win, size);
            if (!s) return 0;
        }
    }
    s->target->SetDpi(dpi, dpi);
    ++s->frameId;
    s->target->BeginDraw();
    s->target->Clear(rgba(bg));
    s->drawing = true;
    s->error = false;
    activeWindow = hwnd;
    activeSurface = s;
    return 1;
}

extern "C" uint32_t sui_render_end(uint64_t hwnd) {
    Surface *surf = surface(hwnd);
    if (!surf || !surf->drawing) return 0;
    if (activeWindow == hwnd) activeSurface = nullptr;
    if (surf->depth) surf->error = true;
    while (surf->depth) { surf->target->PopAxisAlignedClip(); --surf->depth; }
    surf->drawing = false;
    const bool hadError = surf->error;
    EndScope scope(surf->target);
    auto *s = &scope;
    if (FAILED(s->target->EndDraw())) {
        sui_render_release(hwnd);
        return (!hadError && scope.end.hr == D2DERR_RECREATE_TARGET) ? 2 : 0;
    }
    if (surf->requestHardware)
        surf->requestHardware = !prepareHardware((HWND)(uintptr_t)hwnd, surf->target->GetPixelSize());
    if (surf->firstSoftwareFrame) {
        surf->firstSoftwareFrame = false;
        SetTimer((HWND)(uintptr_t)hwnd, firstFrameTimer, 50, repaintAfterShow);
    }
    return !hadError;
}

extern "C" void sui_render_box(uint64_t hwnd, float x, float y, float w, float h,
                               uint32_t color, float radius, float stroke) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing) return;
    const auto r = D2D1::RoundedRect(D2D1::RectF(x, y, x + w, y + h), radius, radius);
    s->brush->SetColor(rgba(color));
    if (stroke > 0) s->target->DrawRoundedRectangle(r, s->brush, stroke);
    else s->target->FillRoundedRectangle(r, s->brush);
}

extern "C" void sui_render_line(uint64_t hwnd, float x, float y, float x2, float y2,
                                uint32_t color, float stroke) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing) return;
    s->brush->SetColor(rgba(color));
    s->target->DrawLine(D2D1::Point2F(x,y), D2D1::Point2F(x2,y2), s->brush, stroke);
}

static void applyTracking(IDWriteTextLayout *layout, float tracking) {
    IDWriteTextLayout1 *spaced = nullptr;
    if (SUCCEEDED(layout->QueryInterface(IID_PPV_ARGS(&spaced)))) {
        spaced->SetCharacterSpacing(0,tracking,0,{0,UINT32_MAX});
        drop(spaced);
    }
}

static void drawLabel(uint64_t hwnd, float x, float y, float w, float h,
        const char *bytes, size_t n, float size, uint32_t color, uint32_t weight, const float *tracking) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing || !n) return;
    s->brush->SetColor(rgba(color));
    if (face.params && s->textFrame != s->frameId) {
        s->target->SetTextAntialiasMode(D2D1_TEXT_ANTIALIAS_MODE_GRAYSCALE);
        s->target->SetTextRenderingParams(face.params);
        s->textFrame = s->frameId;
    }
    const auto flags = (D2D1_DRAW_TEXT_OPTIONS)(D2D1_DRAW_TEXT_OPTIONS_CLIP | D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT |
        (face.params ? D2D1_DRAW_TEXT_OPTIONS_NO_SNAP : 0));
    const auto origin = D2D1::Point2F(x, y);
    bool cache = bytes && n <= sizeof(Label::key);
    uint32_t hash = 0;
    if (cache) {
        hash = hashLabel(bytes, n, weight, size, w, h);
        for (auto slot = s->buckets[hash % labelSlots]; slot; slot = slot->next) {
            if (slot->hash == hash && slot->length == n && slot->weight == weight && slot->size == size &&
                slot->w == w && slot->h == h && slot->explicitTracking == (tracking != nullptr) &&
                (!tracking || slot->tracking == *tracking) && memcmp(slot->key, bytes, n) == 0) {
                slot->stamp = ++s->labelClock;
                s->target->DrawTextLayout(origin, slot->layout, s->brush, flags);
                return;
            }
        }
    }
    Wide value(bytes, n);
    auto font = get_font(s, size, weight);
    if (!font || !value.ptr) { s->error = true; return; }
    bool rtl = rightToLeft(value);
    if (cache || face.collection || tracking || rtl) {
        IDWriteTextLayout *layout = nullptr;
        if (SUCCEEDED(s->write->CreateTextLayout(value.ptr, value.len, font, w, h, &layout))) {
            applyFace(layout, size, weight);
            if (tracking) applyTracking(layout,*tracking);
            if (rtl) alignRTL(layout);
            if (!cache) {
                s->target->DrawTextLayout(origin, layout, s->brush, flags);
                drop(layout);
                return;
            }
            Label *victim = cacheLabel(s, hash);
            victim->layout = layout;
            victim->length = (uint32_t)n;
            victim->weight = weight;
            victim->explicitTracking = tracking != nullptr;
            victim->tracking = tracking ? *tracking : 0.f;
            victim->w = w; victim->h = h; victim->size = size;
            victim->stamp = ++s->labelClock;
            memcpy(victim->key, bytes, n);
            s->target->DrawTextLayout(origin, victim->layout, s->brush, flags);
            return;
        }
    }
    s->target->DrawText(value.ptr, value.len, font, D2D1::RectF(x, y, x + w, y + h), s->brush, flags);
}

extern "C" void sui_render_label(uint64_t hwnd, float x, float y, float w, float h,
        const char *bytes, size_t n, float size, uint32_t color, uint32_t weight) {
    drawLabel(hwnd,x,y,w,h,bytes,n,size,color,weight,nullptr);
}

extern "C" void sui_render_clip(uint64_t hwnd, float x, float y, float w, float h) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing) return;
    auto r = D2D1::RectF(x, y, x + (w > 0 ? w : 0), y + (h > 0 ? h : 0));
    s->target->PushAxisAlignedClip(r, D2D1_ANTIALIAS_MODE_ALIASED);
    ++s->depth;
}

extern "C" void sui_render_unclip(uint64_t hwnd) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing) return;
    if (!s->depth) { s->error = true; return; }
    s->target->PopAxisAlignedClip();
    --s->depth;
}

extern "C" uint32_t sui_render_tracked_metrics(const char *bytes, size_t n, float size, uint32_t weight,
        float tracking, Metrics *out) {
    if (!out || !isfinite(tracking)) return 0;
    Wide value(bytes, n);
    Measure m(value, size, weight);
    if (!m.layout) return 0;
    if (tracking != 0) applyTracking(m.layout,tracking);
    DWRITE_TEXT_METRICS text;
    DWRITE_LINE_METRICS line;
    UINT32 count;
    if (FAILED(m.layout->GetMetrics(&text)) ||
        FAILED(m.layout->GetLineMetrics(&line, 1, &count)) || count != 1) return 0;
    *out = {text.widthIncludingTrailingWhitespace, text.height, line.baseline};
    return 1;
}

extern "C" uint32_t sui_render_metrics(const char *bytes, size_t n, float size, uint32_t weight, Metrics *out) {
    return sui_render_tracked_metrics(bytes,n,size,weight,0,out);
}

extern "C" uint64_t sui_render_hit(const char *bytes, size_t n, float size, uint32_t weight, float x) {
    Wide value(bytes, n);
    Measure m(value, size, weight);
    DWRITE_HIT_TEST_METRICS hit;
    DWRITE_TEXT_METRICS text;
    BOOL trailing, inside;
    if (!m.layout || FAILED(m.layout->GetMetrics(&text)) || text.lineCount != 1 ||
        FAILED(m.layout->HitTestPoint(x, 0, &trailing, &inside, &hit))) return UINT64_MAX;
    UINT32 index = hit.textPosition + (trailing ? hit.length : 0);
    if (index == 0) return 0;
    if (index >= value.len) return n;
    const int offset = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, value.ptr, (int)index,
                                            nullptr, 0, nullptr, nullptr);
    return offset > 0 ? (uint64_t)offset : UINT64_MAX;
}


extern "C" uint32_t sui_render_caret(float w, float h, const char *bytes, size_t n,
        uint64_t byte, float size, uint32_t weight, SuiCaret *out) {
    if (!out || (!bytes && n) || byte > n || n > INT_MAX || !(w > 0) || !(h > 0)) return 0;
    Wide value(bytes, n);
    Measure m(value, size, weight, w, h, true);
    if (!m.layout) return 0;
    UINT32 at = byte ? MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, bytes, (int)byte, nullptr, 0) : 0;
    return (!byte || at) && caretPosition(m.layout, at, value.len, w, *out);
}

extern "C" uint32_t sui_render_cursor_stops(const char *s, size_t n, float size, uint32_t weight,
        const uint64_t *offsets, size_t count, float *positions, size_t capacity) {
    if (!sui_cursor_request(s,n,size,offsets,count,positions,capacity)) return 0;
    Wide value(s,n);
    Measure m(value,size,weight);
    DWRITE_TEXT_METRICS line;
    if (!m.layout || FAILED(m.layout->GetMetrics(&line)) || line.lineCount != 1) return 0;
    UINT32 at = 0;
    for (size_t i = 0; i < count; ++i) {
        if (i) at += sui_utf16_units(s,offsets[i-1],offsets[i]);
        SuiCaret bar;
        if (at > value.len || !caretPosition(m.layout,at,value.len,1000000.f,bar)) return 0;
        positions[i] = bar.x;
    }
    return 1;
}

extern "C" void sui_render_mark(uint64_t hwnd, float x, float y, float w, float h,
        const char *bytes, size_t n, uint64_t first, uint64_t last, float size, uint32_t color, uint32_t weight) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing) return;
    Wide value(bytes, n);
    auto font = get_font(s, size, weight);
    IDWriteTextLayout *layout = nullptr;
    if (!font || !value.ptr || first > last || last > n) { s->error = true; return; }
    // DirectWrite indexes UTF-16 code units. Convert validated UTF-8 prefix lengths.
    const UINT32 a = first ? MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, bytes, (int)first, nullptr, 0) : 0;
    const UINT32 b = last == first ? a : MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, bytes, (int)last, nullptr, 0);
    if ((first && !a) || (last && !b) || FAILED(s->write->CreateTextLayout(value.ptr, value.len, font, w, h, &layout))) {
        s->error = true;
        return;
    }
    applyFace(layout, size, weight);
    if (rightToLeft(value)) alignRTL(layout);
    s->brush->SetColor(rgba(color));
    s->target->PushAxisAlignedClip(D2D1::RectF(x, y, x + w, y + h), D2D1_ANTIALIAS_MODE_ALIASED);
    if (a == b) {
        SuiCaret caret = {};
        if (caretPosition(layout, a, value.len, w, caret)) {
            float left = x + caret.x, top = y + caret.y;
            s->target->FillRectangle(D2D1::RectF(left, top, left + 1.f, top + caret.height), s->brush);
        } else s->error = true;
    } else {
        DWRITE_HIT_TEST_METRICS stackHits[8];
        DWRITE_HIT_TEST_METRICS *hits = stackHits;
        UINT32 count = 0;
        HRESULT hr = layout->HitTestTextRange(a, b - a, x, y, hits, 8, &count);
        if (hr == E_NOT_SUFFICIENT_BUFFER && count > 8) {
            hits = (DWRITE_HIT_TEST_METRICS *)HeapAlloc(GetProcessHeap(), 0, (size_t)count * sizeof(*hits));
            if (hits) hr = layout->HitTestTextRange(a, b - a, x, y, hits, count, &count);
        }
        if (SUCCEEDED(hr)) {
            for (UINT32 i = 0; i < count; ++i) {
                auto &r = hits[i];
                s->target->FillRectangle(D2D1::RectF(r.left, r.top, r.left + r.width, r.top + r.height), s->brush);
            }
        } else s->error = true;
        if (hits && hits != stackHits) HeapFree(GetProcessHeap(), 0, hits);
    }
    s->target->PopAxisAlignedClip();
    drop(layout);
}

#include "premium_win.inc"
