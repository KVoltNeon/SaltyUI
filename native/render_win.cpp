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
constexpr size_t maskSlots = 512;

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
    float w, h, size, tracking, baseline;
    bool explicitTracking;
    char key[96];
};

struct Contour {
    ID2D1PathGeometry *path;
    size_t length;
    char key[256];
};

struct Ink {
    uint64_t detail;
    uint32_t rgb;
    bool operator==(const Ink &other) const {
        return detail == other.detail && rgb == other.rgb;
    }
};

struct GlyphMask {
    IDWriteFontFace *font;
    ID2D1Bitmap *bitmap;
    UINT16 glyph;
    float size, phase, glide, stretch, left, top;
    Ink ink;
    float opacity;
};

// Rune 4db55851 raster/fp16.rs stores premultiplied layer pixels in
// binary16, truncating toward zero before applying the group opacity.
static float layerChannel(float value) {
    if (value < 0x1p-14f) return floorf(value*0x1p24f)*0x1p-24f;
    uint32_t bits;
    memcpy(&bits,&value,sizeof(bits));
    bits &= 0xffffe000u;
    memcpy(&value,&bits,sizeof(bits));
    return value;
}

// Only the duration of a single paint group. Use a bounded scratch
// surface for overlapping translucent outlines, ink and separators.
// Direct2D's software layer otherwise rounds every primitive to BGRA8.
struct InkLayer {
    D2D1_COLOR_F *data;
    int left, top, w, h;
    D2D1_RECT_F label;
    void over(int x, int y, D2D1_COLOR_F src, float amount) {
        x -= left; y -= top;
        if (x<0 || x>=w || y<0 || y>=h || !amount) return;
        auto &d=data[y*w+x];
        float a=layerChannel(src.a/255*amount);
        auto blend=[&](float c,float base) {
            return layerChannel(layerChannel(c/255*amount)+base*(1-a));
        };
        d={blend(src.r,d.r),blend(src.g,d.g),blend(src.b,d.b),layerChannel(a+d.a*(1-a))};
    }
    void clear() {
        if (data) HeapFree(GetProcessHeap(),0,data);
        data=nullptr;
    }
};

struct Surface {
    InkLayer group;
    GlyphMask *masks;
    struct { ID2D1Bitmap *bitmap; float radius, stroke, top, bottom; uint32_t color, detail; } corners[2];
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
    IDWriteRenderingParams3 *textParams;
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

void clearMasks(Surface *s) {
    if (!s->masks) return;
    for (size_t i=0; i<maskSlots; ++i) {
        drop(s->masks[i].bitmap);
        drop(s->masks[i].font);
    }
    HeapFree(GetProcessHeap(),0,s->masks);
    s->masks = nullptr;
}

Surface *surface(uint64_t hwnd) {
    if (activeSurface && activeWindow == hwnd) return activeSurface;
    return (Surface *)GetPropW((HWND)(uintptr_t)hwnd, key);
}

void clearTextCache(Surface *s) {
    if (!s) return;
    drop(s->backdrop);
    clearMasks(s);
    for (auto &slot : s->labels) { drop(slot.layout); slot = {}; }
    memset(s->buckets, 0, sizeof(s->buckets));
    s->labelCount = 0;
    for (auto &slot : s->formats) { drop(slot.font); slot = {}; }
    s->labelClock = 0;
    s->next = 0;
}

void clearVectorCache(Surface *s) {
    for (auto &mask : s->corners) drop(mask.bitmap);
    drop(s->backdrop);
    for (auto &layer : s->layers) drop(layer);
    s->layerDepth = 0;
    for (auto &slot : s->contours) drop(slot.path);
    drop(s->roundStroke);
}

void destroy(Surface *s) {
    if (!s) return;
    clearVectorCache(s);
    s->group.clear();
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
// Optional private, static TrueType outlines. MM_TEXT with negative lfHeight
// asks for a device-pixel em. Never round fractional ppem into another size.
struct OutlineSource {
    IDWriteGdiInterop *interop = nullptr;
    HANDLE resource = nullptr;
    struct Slot {
        IDWriteFontFace *face = nullptr;
        int size = 0;
        HDC dc = nullptr;
        HFONT font = nullptr;
        void clear() {
            if (dc) DeleteDC(dc);
            if (font) DeleteObject(font);
            if (face) face->Release();
            *this = {};
        }
    } slots[2];
    unsigned next = 0;

    void clear() {
        for (auto &s : slots) s.clear();
        if (resource) RemoveFontMemResourceEx(resource);
        if (interop) interop->Release();
        resource = nullptr;
        interop = nullptr;
    }

    bool load(IDWriteFactory *factory, const WCHAR *path) {
        clear();
        HANDLE f = CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,
            nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
        if (f == INVALID_HANDLE_VALUE) return false;
        LARGE_INTEGER bytes;
        HANDLE map = GetFileSizeEx(f,&bytes) && bytes.QuadPart > 0 && bytes.QuadPart <= 16*1024*1024
            ? CreateFileMappingW(f,nullptr,PAGE_READONLY,0,0,nullptr) : nullptr;
        CloseHandle(f);
        if (!map) return false;
        auto data = MapViewOfFile(map,FILE_MAP_READ,0,0,0);
        CloseHandle(map);
        if (!data) return false;
        DWORD fonts = 0;
        if (SUCCEEDED(factory->GetGdiInterop(&interop)))
            resource = AddFontMemResourceEx(data,bytes.LowPart,nullptr,&fonts);
        UnmapViewOfFile(data); // GDI copies the bytes into process-private memory.
        if (!resource) clear();
        return resource != nullptr;
    }

    // LOGFONT is a matching request. Reject substitution even when a system
    // face shares its family name. Glyph IDs belong to this exact face.
    static bool same(HDC dc, IDWriteFontFace *face, DWORD tag) {
        const void *data = nullptr;
        void *context = nullptr;
        UINT32 len = 0;
        BOOL found = FALSE;
        if (FAILED(face->TryGetFontTable(tag,&data,&len,&context,&found)) || !found) return false;
        bool ok = len && len <= 16*1024*1024 && GetFontData(dc,tag,0,nullptr,0) == len;
        BYTE chunk[4096];
        for (DWORD i=0; ok && i<len; i+=sizeof(chunk)) {
            DWORD n = len-i < sizeof(chunk) ? len-i : sizeof(chunk);
            ok = GetFontData(dc,tag,i,chunk,n) == n &&
                !memcmp(chunk,static_cast<const BYTE *>(data)+i,n);
        }
        face->ReleaseFontTable(context);
        return ok;
    }

    bool read(IDWriteFontFace *face, UINT16 glyph, float size, BYTE *buf, DWORD capacity, DWORD &used, BYTE *fine, bool &refined) {
        used = 0;
        if (!resource || !face || !(size >= 1 && size <= 64) || size != floorf(size) || !buf || !capacity) return false;
        Slot *slot = nullptr;
        for (auto &s : slots)
            if (s.face == face && s.size == size) { slot = &s; break; }
        if (!slot) {
            if (face->GetSimulations() != DWRITE_FONT_SIMULATIONS_NONE) return false;
            IDWriteFontFace5 *f = nullptr;
            if (FAILED(face->QueryInterface(IID_PPV_ARGS(&f)))) return false;
            bool eligible = !f->HasVariations() && !f->IsColorFont();
            f->Release();
            LOGFONTW lf = {};
            if (!eligible || FAILED(interop->ConvertFontFaceToLOGFONT(face,&lf))) return false;
            lf.lfHeight = -(int)size;
            lf.lfWidth = 0;
            Slot &s = slots[next++%2];
            s.clear();
            s.dc = CreateCompatibleDC(nullptr);
            s.font = CreateFontIndirectW(&lf);
            if (!s.dc || !s.font || !SelectObject(s.dc,s.font) ||
                !same(s.dc,face,DWRITE_MAKE_OPENTYPE_TAG('h','e','a','d')) ||
                !same(s.dc,face,DWRITE_MAKE_OPENTYPE_TAG('f','p','g','m')) ||
                !same(s.dc,face,DWRITE_MAKE_OPENTYPE_TAG('p','r','e','p')) ||
                !same(s.dc,face,DWRITE_MAKE_OPENTYPE_TAG('c','v','t',' ')) ||
                !same(s.dc,face,DWRITE_MAKE_OPENTYPE_TAG('l','o','c','a')) ||
                !same(s.dc,face,DWRITE_MAKE_OPENTYPE_TAG('g','l','y','f'))) {
                s.clear();
                return false;
            }
            face->AddRef();
            s.face = face;
            s.size = (int)size;
            slot = &s;
        }
        const MAT2 identity = {{0,1},{0,0},{0,0},{0,1}};
        GLYPHMETRICS metrics;
        DWORD n = GetGlyphOutlineW(slot->dc,glyph,GGO_NATIVE|GGO_GLYPH_INDEX,&metrics,capacity,buf,&identity);
        if (n == GDI_ERROR || n > capacity) return false;
        used = n;
        // Rune rune-font/src/hint/composite.rs rounds component offsets only
        // vertically. GDI rounds both axes. Keep the native hinted y, but
        // ask for the unhinted outline at 64x to recover both x and
        // the design y coordinates used by vertical interpolation.
        const MAT2 wide = {{0,64},{0,0},{0,0},{0,64}};
        refined = n >= sizeof(TTPOLYGONHEADER) &&
            GetGlyphOutlineW(slot->dc,glyph,GGO_NATIVE|GGO_GLYPH_INDEX|GGO_UNHINTED,&metrics,capacity,fine,&wide) == n;
        return true;
    }
};


struct PrivateFace {
    OutlineSource outlines;
    IDWriteFontCollection2 *collection;
    IDWriteFactory2 *analysis;
    IDWriteRenderingParams3 *params[8];
    IDWriteFontFace5 *unhinted;
    float roundHeight;
    WCHAR family[256];
    float tracking, displayAt, displayEm;
};
PrivateFace face = {};
bool fontsInUse = false;

// Windfoil Chromium coverage exponent from Rune 4db55851,
// rune-text-raster/src/raster/coretext_match.rs (MIT).
static float inkExponent(float r, float g, float b) {
    // Keep the same f32 rounding between luma and gamma as Rune.
#ifdef __clang__
#pragma clang fp contract(off)
#endif
    float luma = 0.2126f*(r/255)+0.7152f*(g/255)+0.0722f*(b/255);
    float line = 1.12f+(0.45f-1.12f)*luma;
    luma *= 255;
    constexpr float correction[][2] = {{22.5f,0},{48,.143f},{80,.148f},{92,.177f},
        {112,.107f},{127.5f,0},{128.5f,0},{144,.078f},{173.5f,0}};
    float x = 0, y = 0;
    for (auto &point : correction) {
        if (luma <= point[0]) return line+y+(point[1]-y)*(luma-x)/(point[0]-x);
        x = point[0]; y = point[1];
    }
    return line;
}

// Like the Linux small-face path, fit only unhinted variable outlines.
// TrueType maxp v1 maxSizeOfInstructions is big-endian at offset 26
// (Rune 4db55851, windows/direct_write.rs). Unknown formats stay native.
static void inspectSmallFace(IDWriteFontFamily *family) {
    IDWriteFont *font = nullptr;
    IDWriteFontFace *glyphs = nullptr;
    if (SUCCEEDED(family->GetFirstMatchingFont(DWRITE_FONT_WEIGHT_NORMAL,
            DWRITE_FONT_STRETCH_NORMAL,DWRITE_FONT_STYLE_NORMAL,&font)) &&
        SUCCEEDED(font->CreateFontFace(&glyphs))) {
        const void *table = nullptr;
        void *context = nullptr;
        UINT32 bytes = 0;
        BOOL exists = FALSE;
        if (SUCCEEDED(glyphs->TryGetFontTable(DWRITE_MAKE_OPENTYPE_TAG('m','a','x','p'),
                &table,&bytes,&context,&exists)) && exists) {
            auto data = static_cast<const uint8_t *>(table);
            bool plain = bytes >= 32 && !memcmp(data,"\0\1\0\0",4) && !data[26] && !data[27];
            glyphs->ReleaseFontTable(context);
            // A round lowercase glyph includes the overshoot above the flat x-height.
            UINT32 ch = 'o';
            UINT16 id = 0;
            DWRITE_FONT_METRICS metrics;
            DWRITE_GLYPH_METRICS ink;
            glyphs->GetMetrics(&metrics);
            if (plain && metrics.designUnitsPerEm && SUCCEEDED(glyphs->GetGlyphIndices(&ch,1,&id)) && id &&
                SUCCEEDED(glyphs->GetDesignGlyphMetrics(&id,1,&ink)) &&
                SUCCEEDED(glyphs->QueryInterface(IID_PPV_ARGS(&face.unhinted)))) {
                if (face.unhinted->HasVariations())
                    face.roundHeight = (ink.verticalOriginY-ink.topSideBearing)/(float)metrics.designUnitsPerEm;
                else drop(face.unhinted);
            }
        }
    }
    drop(glyphs); drop(font);
}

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
    // Approximate Rune 4db55851 windows/skia_gamma.rs with DirectWrite grayscale
    // coverage. Dark ink needs little gamma correction, light ink much more.
    if (ok) {
        if (tracking == 0 && at == 0 && em == 0) {
            inspectSmallFace(family);
            factory->QueryInterface(IID_PPV_ARGS(&face.analysis));
        }
        auto params = [&](float gamma, float contrast) {
            IDWriteRenderingParams3 *p = nullptr;
            factory->CreateCustomRenderingParams(gamma,0,contrast,0,DWRITE_PIXEL_GEOMETRY_FLAT,
                DWRITE_RENDERING_MODE1_NATURAL_SYMMETRIC,DWRITE_GRID_FIT_MODE_ENABLED,&p);
            return p;
        };
        face.params[0] = face.params[1] = face.params[2] = params(1.1f,0);
        face.params[3] = params(1,0.1f);
        face.params[4] = params(1,0.5f);
        face.params[5] = params(1.9f,1.2f);
        face.params[6] = face.params[7] = params(2.2f,0.5f);
    }
    drop(names); drop(family); drop(set); drop(builder); drop(factory);
    if (!ok) { drop(collection); return 0; }
    face.collection = collection;
    if (face.analysis && !face.unhinted) face.outlines.load(write,absolute);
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

// A combining accent on a space has no letter to attach to. DirectWrite
// removes its advance, while Rune 4db55851 keeps the font's nominal advance.
// Set a cluster minimum without inserting bytes or extra caret positions.
UINT32 nextMarkedSpace(const Wide &text, UINT32 i = 0) {
    for (; i+1 < text.len; ++i) {
        if (text.ptr[i] != L' ' || text.ptr[i+1] < 0x300) continue;
        WORD type;
        if (GetStringTypeW(CT_CTYPE3, text.ptr+i+1, 1, &type) && (type & C3_NONSPACING)) return i;
    }
    return text.len;
}

void spaceMarks(IDWriteTextLayout *layout, const Wide &text, UINT32 i) {
    if (i == text.len) return;
    IDWriteTextLayout1 *spaced = nullptr;
    IDWriteFontCollection *collection = nullptr;
    IDWriteFontFamily *family = nullptr;
    IDWriteFont *font = nullptr;
    IDWriteFontFace *glyphs = nullptr;
    WCHAR name[256];
    UINT32 index;
    BOOL found;
    if (SUCCEEDED(layout->QueryInterface(IID_PPV_ARGS(&spaced))) &&
        SUCCEEDED(layout->GetFontFamilyName(0,name,256)) &&
        SUCCEEDED(layout->GetFontCollection(0,&collection)) && collection &&
        SUCCEEDED(collection->FindFamilyName(name,&index,&found)) && found &&
        SUCCEEDED(collection->GetFontFamily(index,&family)) &&
        SUCCEEDED(family->GetFirstMatchingFont(layout->GetFontWeight(),layout->GetFontStretch(),
                                               layout->GetFontStyle(),&font)) &&
        SUCCEEDED(font->CreateFontFace(&glyphs))) {
        DWRITE_FONT_METRICS metrics;
        glyphs->GetMetrics(&metrics);
        float scale = layout->GetFontSize() / metrics.designUnitsPerEm;
        for (; i < text.len; i = nextMarkedSpace(text,i+2)) {
            UINT32 chars[] = {L' ',text.ptr[i+1]};
            UINT16 ids[2];
            DWRITE_GLYPH_METRICS sizes[2];
            float before, after, minimum;
            if (FAILED(glyphs->GetGlyphIndices(chars,2,ids)) || !ids[0] || !ids[1] ||
                FAILED(glyphs->GetDesignGlyphMetrics(ids,2,sizes)) ||
                FAILED(spaced->GetCharacterSpacing(i,&before,&after,&minimum))) continue;
            float width = scale * (sizes[0].advanceWidth + sizes[1].advanceWidth);
            if (width > minimum) spaced->SetCharacterSpacing(before,after,width,{i,2});
        }
    }
    drop(glyphs); drop(font); drop(family); drop(collection); drop(spaced);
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
            clearMasks(s);
            drop(s->brush);
            drop(s->target);
            drop(s->d2d);
            s->d2d = p->factory; p->factory = nullptr;
            s->target = p->target; p->target = nullptr;
            s->textParams = nullptr;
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
        spaceMarks(layout,value,nextMarkedSpace(value));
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

// The scene stores straight RGBA bytes. For partial edge coverage, restore
// the fractional part of the premultiplied color before applying the ramp.
static D2D1_COLOR_F boxSource(uint32_t color, uint32_t detail) {
    const auto c = rgba(color);
    const float alpha = float(color & 255);
    if (!detail) return D2D1::ColorF(c.r*alpha,c.g*alpha,c.b*alpha,alpha);
    auto channel = [=](float value, unsigned shift) {
        return nearbyintf(value)+(int((detail>>shift)&255)-128)/256.f;
    };
    return D2D1::ColorF(channel(c.r*alpha,24),channel(c.g*alpha,16),channel(c.b*alpha,8),channel(alpha,0));
}

static void beginInkLayer(Surface *s,float x,float y,float w,float h) {
    float dx,dy;
    s->target->GetDpi(&dx,&dy);
    const float limit=(float)s->target->GetMaximumBitmapSize();
    if (s->scaledLayers || s->group.data || dx!=96 || dy!=96 || w>limit || h>limit ||
        fabsf(x)>16777216 || fabsf(y)>16777216 || x!=floorf(x) || y!=floorf(y) ||
        w!=floorf(w) || h!=floorf(h) || w*h>262144 || w<1 || h<1) return;
    // Reserve space to roll back the whole run on a font fallback.
    auto p=HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,2*int(w)*int(h)*sizeof(D2D1_COLOR_F));
    s->group={static_cast<D2D1_COLOR_F *>(p),int(x),int(y),int(w),int(h),{}};
}

static void finishInkLayer(Surface *s,float opacity) {
    auto &g=s->group;
    if (!g.data) return;
    auto p=reinterpret_cast<BYTE *>(g.data);
    for (int i=0;i<g.w*g.h;i++) {
        auto c=g.data[i];
        *p++=(BYTE)nearbyintf(c.b*opacity*255);
        *p++=(BYTE)nearbyintf(c.g*opacity*255);
        *p++=(BYTE)nearbyintf(c.r*opacity*255);
        *p++=(BYTE)nearbyintf(c.a*opacity*255);
    }
    ID2D1Bitmap *bitmap=nullptr;
    auto props=D2D1::BitmapProperties(D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,D2D1_ALPHA_MODE_PREMULTIPLIED));
    if (SUCCEEDED(s->target->CreateBitmap(D2D1::SizeU(g.w,g.h),g.data,g.w*4,props,&bitmap))) {
        s->target->DrawBitmap(bitmap,D2D1::RectF(g.left,g.top,g.left+g.w,g.top+g.h),
            1,D2D1_BITMAP_INTERPOLATION_MODE_NEAREST_NEIGHBOR);
        drop(bitmap);
    } else s->error=true;
    g.clear();
}

static float edgeCoverage(float x,float y,float radius,float line) {
    float a=radius-.5f-x,b=radius-.5f-y;
    float ax=fmaxf(0,a),by=fmaxf(0,b);
    float d=.5f+radius-sqrtf(ax*ax+by*by)-fminf(0,fmaxf(a,b));
    return fminf(1,fmaxf(0,d))-(line ? fminf(1,fmaxf(0,d-line)) : 0);
}

// Rune 4db55851 rect_fast.wgsl evaluates coverage at pixel centers. Stretch
// only the constant middle column and row, retaining both fractional ends.
static bool pixelBox(Surface *s, float x, float y, float w, float h, uint32_t color, float radius, float stroke, uint32_t detail = 0) {
    if (s->scaledLayers || (!stroke && (!radius || (color & 255) == 255))) return false;
    D2D1::Matrix3x2F transform;
    s->target->GetTransform(&transform);
    if (!transform.IsIdentity()) return false;
    float dx,dy;
    s->target->GetDpi(&dx,&dy);
    const float scale = dx/96, r = radius ? (radius+stroke*.5f)*scale : 0, line = stroke*scale;
    const float left = (x-stroke*.5f)*scale, top = (y-stroke*.5f)*scale;
    const float right = (x+w+stroke*.5f)*scale, bottom = (y+h+stroke*.5f)*scale;
    if (!isfinite(left) || !isfinite(top) || !isfinite(right) || !isfinite(bottom)) return false;
    const float u = top-floorf(top), v = ceilf(bottom)-bottom;
    const float band = fmaxf(r,line), upper = ceilf(band+u), lower = ceilf(band+v);
    constexpr int side = 35;
    if (!radius && (!detail || (!u && !v))) {
        s->target->DrawRectangle(D2D1::RectF(x,y,x+w,y+h),s->brush,stroke);
        return true;
    }
    if (dx != dy || band < 1 || band > 16 || right-left < 2*band || ceilf(bottom)-floorf(top) < upper+lower ||
        r != floorf(r) || line != floorf(line) || left != floorf(left) || right != floorf(right)) return false;
    auto &tile = s->corners[line>0];
    if (!tile.bitmap) {
        auto props = D2D1::BitmapProperties(D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,D2D1_ALPHA_MODE_PREMULTIPLIED));
        if (FAILED(s->target->CreateBitmap(D2D1::SizeU(side,side),props,&tile.bitmap))) return false;
        tile.radius = -1;
    }
    if (tile.radius != r || tile.stroke != line || tile.color != color || tile.detail != detail || tile.top != u || tile.bottom != v) {
        BYTE data[side*side*4];
        const int n = int(2*band)+1, m = int(upper+lower)+1;
        const auto c = boxSource(color,detail);
        for (int j=0;j<m;j++) for (int i=0;i<n;i++) {
            float coverage=edgeCoverage(fminf(i,n-i-1),fminf(j-u,m-j-1-v),r,line);
            BYTE *p = data+4*(j*n+i);
            p[0]=(BYTE)nearbyintf(c.b*coverage); p[1]=(BYTE)nearbyintf(c.g*coverage);
            p[2]=(BYTE)nearbyintf(c.r*coverage); p[3]=(BYTE)nearbyintf(c.a*coverage);
        }
        const auto area = D2D1::RectU(0,0,n,m);
        if (FAILED(tile.bitmap->CopyFromMemory(&area,data,n*4))) return false;
        tile.radius=r; tile.stroke=line; tile.color=color; tile.detail=detail; tile.top=u; tile.bottom=v;
    }
    const float sx[] = {0,band,band+1,2*band+1}, sy[] = {0,upper,upper+1,upper+lower+1};
    const float tx[] = {left,left+band,right-band,right};
    const float ty[] = {floorf(top),floorf(top)+upper,ceilf(bottom)-lower,ceilf(bottom)};
    for (int i=0;i<3;i++) for (int j=0;j<3;j++) {
        if ((line && i==1 && j==1) || tx[i]>=tx[i+1] || ty[j]>=ty[j+1]) continue;
        // Shrink each stretched source span within its constant texel.
        // Fixed-point stepping on a wide target can round into a neighbor.
        const float insetX = i == 1 ? .25f : 0, insetY = j == 1 ? .25f : 0;
        s->target->DrawBitmap(tile.bitmap,D2D1::RectF(tx[i]/scale,ty[j]/scale,tx[i+1]/scale,ty[j+1]/scale),
            1,D2D1_BITMAP_INTERPOLATION_MODE_NEAREST_NEIGHBOR,D2D1::RectF(sx[i]+insetX,sy[j]+insetY,sx[i+1]-insetX,sy[j+1]-insetY));
    }
    return true;
}

static void drawBox(uint64_t hwnd, float x, float y, float w, float h, uint32_t color, float radius, float stroke, uint32_t detail) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing) return;
    const auto r = D2D1::RoundedRect(D2D1::RectF(x, y, x + w, y + h), radius, radius);
    s->brush->SetColor(rgba(color));
    auto &g=s->group;
    if (g.data) {
        auto c=boxSource(color,detail);
        float l=x-stroke*.5f, t=y-stroke*.5f;
        for (int j=0;j<g.h;j++) for (int i=0;i<g.w;i++) {
            float u=g.left+i-l,v=g.top+j-t;
            float a=edgeCoverage(fminf(u,w+stroke-u-1),fminf(v,h+stroke-v-1),radius+stroke*.5f,stroke);
            g.over(g.left+i,g.top+j,c,a);
        }
        return;
    }
    if (pixelBox(s,x,y,w,h,color,radius,stroke,detail)) return;
    // Rune 4db55851 rect_fast.wgsl quantizes premultiplied RGBA after
    // coverage. Direct2D can round the brush first, then round again
    // at a fractional edge. Isolate the two straight horizontal spans.
    const unsigned alpha = color & 255;
    if (!stroke && alpha && alpha < 255 && !s->scaledLayers) {
        float dx, dy;
        s->target->GetDpi(&dx, &dy);
        dx /= 96; dy /= 96;
        const float left = ceilf((x+radius)*dx)/dx, right = floorf((x+w-radius)*dx)/dx;
        const float top = y*dy, bottom = (y+h)*dy;
        const float first = ceilf(top), last = floorf(bottom);
        const float x0=x*dx,x1=(x+w)*dx;
        const bool horizontal=first>top || bottom>last;
        const bool vertical=!radius && (x0!=floorf(x0) || x1!=floorf(x1));
        if (left<=right && first<=last && (horizontal || vertical)) {
            if (radius) {
                // The fallback rounded path owns its two corner bands.
                auto band = [&](float a, float b) {
                    if (a>=b) return;
                    s->target->PushAxisAlignedClip(D2D1::RectF(a,floorf(top)/dy,b,ceilf(bottom)/dy),D2D1_ANTIALIAS_MODE_ALIASED);
                    s->target->FillRoundedRectangle(r,s->brush);
                    s->target->PopAxisAlignedClip();
                };
                band(floorf(x0)/dx,left);
                band(right,ceilf(x1)/dx);
            }
            // Rune's square distance field uses the nearer edge when
            // both axes are fractional. Round the covered source once.
            const auto c=boxSource(color,detail);
            const float xs[]={floorf(x0)/dx,left,right,ceilf(x1)/dx};
            const float ys[]={floorf(top),first,last,ceilf(bottom)};
            const float u[]={ceilf(x0)-x0,1,x1-floorf(x1)};
            const float v[]={first-top,1,bottom-last};
            for (int i=0;i<3;++i) {
                if ((radius && i!=1) || xs[i]>=xs[i+1]) continue;
                for (int j=0;j<3;++j) {
                    if (ys[j]>=ys[j+1]) continue;
                    float amount=fminf(u[i],v[j]);
                    float a=nearbyintf(c.a*amount);
                    if (!a) continue;
                    s->brush->SetColor(D2D1::ColorF(nearbyintf(c.r*amount)/a,nearbyintf(c.g*amount)/a,
                        nearbyintf(c.b*amount)/a,a/255));
                    s->target->FillRectangle(D2D1::RectF(xs[i],ys[j]/dy,xs[i+1],ys[j+1]/dy),s->brush);
                }
            }
            return;
        }
    }
    if (stroke > 0) s->target->DrawRoundedRectangle(r, s->brush, stroke);
    else s->target->FillRoundedRectangle(r, s->brush);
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
    drawBox(hwnd,x,y,w,h,color,radius,stroke,0);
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

// Cache the original baseline, never a DPI-specific transform. A short line
// box, a second line or a fallback glyph must keep its native placement.
static float fitBaseline(IDWriteTextLayout *layout, const Wide &text, float h) {
    DWRITE_LINE_METRICS line;
    UINT32 count;
    if (FAILED(layout->GetLineMetrics(&line,1,&count)) || count != 1) return 0;
    float margin = (h-line.height)*0.5f;
    if (margin < line.baseline/8 || margin < (line.height-line.baseline)/8) return 0;
    for (UINT32 i=0; i<text.len; ++i)
        if (!face.unhinted->HasCharacter(text.ptr[i])) return 0;
    return margin+line.baseline;
}

// Small unhinted outlines share the x-height fit. Bring nearby cap
// tops and round overshoots to the same grid without changing advances.
static void fitGlyph(IDWriteFontFace *font, UINT16 glyph, float size, float &scale, float &shift, bool &mark) {
    DWRITE_FONT_METRICS m;
    DWRITE_GLYPH_METRICS g;
    font->GetMetrics(&m);
    if (!m.designUnitsPerEm || FAILED(font->GetDesignGlyphMetrics(&glyph,1,&g))) return;
    float unit = size/m.designUnitsPerEm;
    float top = (g.verticalOriginY-g.topSideBearing)*unit;
    float bottom = (g.verticalOriginY-(float)g.advanceHeight+g.bottomSideBearing)*unit;
    float cap = m.capHeight*unit, lower = m.xHeight*unit;
    float zone = fabsf(top-cap) < fabsf(top-lower) ? cap : lower;
    if (top-bottom < 1) return;
    float low = 0, high = roundf(zone*scale);
    bool narrow = false;
    // Rune 4db55851 windfoil.rs uses vertical TrueType hints on instructed
    // faces. Approximate the zones for outlines without those instructions.
    // When there is room above the x-height for a separate stroke,
    // gap and cap, fit both ends of a tall glyph. A diagonal that
    // crosses both zones keeps half-pixel precision in its span.
    if (roundf(cap*scale)-roundf(lower*scale) >= 3 && top > lower+0.25f) {
        narrow = top > cap+0.25f && top <= cap+0.5f && g.advanceWidth*unit <= lower*0.5f;
        if (bottom < -0.25f && top >= cap-0.25f) {
            low = roundf(bottom*scale);
            if (top > cap+0.25f && !narrow) high = low+roundf((top-bottom)*scale*2)*0.5f;
        } else if (fabsf(bottom) > 0.25f || (top > cap+0.25f && !narrow)) return;
        else if (top < cap-0.25f) high = roundf(top*scale);
    } else if (fabsf(top-zone) > 0.25f || fabsf(bottom) > 0.25f) return;
    float fit = (high-low)/(top-bottom);
    if (fit < 1 || fit > 1.2f) return;
    scale = fit;
    shift = bottom*fit-low;
    mark = narrow;
}

// Fit a detached dot to the width of the upright beneath it. Work in
// the supersampled alpha texture, before applying the coverage curve.
static void fitMark(UINT8 *data, int rows, int stride, int sx, int sy) {
    auto empty = [&](int row) {
        for (int i=0; i<stride; ++i) if (data[row*stride+i]) return false;
        return true;
    };
    int top = 0;
    while (top < rows && empty(top)) ++top;
    int gap = top;
    while (gap < rows && !empty(gap)) ++gap;
    int stem = gap;
    while (stem < rows && empty(stem)) ++stem;
    int span = gap-top;
    if (span <= sy || span > 2*sy+1 || stem-gap < sy/2 || stem+sy >= rows) return;
    int width = 0;
    for (int i=0; i<stride; ++i) width += data[(stem+sy)*stride+i];
    int fit = (int)roundf(width*sy/(255.f*sx));
    if (fit < sy || fit >= span) return;
    for (int j=0; j<fit; ++j) {
        int source = (2*j+1)*span/(2*fit);
        if (source != j) memcpy(data+(top+j)*stride,data+(top+source)*stride,stride);
    }
    memset(data+(top+fit)*stride,0,(span-fit)*stride);
}

// DirectWrite's grayscale analysis has only 17 coverage levels. Sample
// horizontally before taking box averages. Preserve native vertical
// hinting on instructed faces. The target owns no cache across handoffs.
// Quadratic box coverage for TrueType outlines. Based on Rune 4db55851
// rune-text-raster/src/outline/{cover,fill}.rs, MIT, Anomaly.
struct InkPoint { float x,y; };
static InkPoint between(InkPoint a, InkPoint b, float t=.5f) {
    return {a.x+t*(b.x-a.x),a.y+t*(b.y-a.y)};
}

// Parameter where a monotone quadratic crosses a pixel edge.
struct InkAxis {
    float first, last, a, b;
    InkAxis(float p, float q, float r) : first(p),last(r),a(p-2*q+r),b(2*(q-p)) {}
    float cross(float edge) const {
        bool up = last >= first;
        if (up ? edge<=first : edge>=first) return 0;
        if (up ? edge>=last : edge<=last) return 1;
        float c = first-edge;
        float d = sqrtf(fmaxf(0,b*b-4*a*c));
        float q = -.5f*(b+(b>=0 ? d : -d));
        bool firstRoot = (b<0)==up;
        float den = firstRoot ? a : q;
        return den ? fminf(1,fmaxf(0,(firstRoot ? q : c)/den)) : 0;
    }
    float slope(float t) const { return 2*a*t+b; }
};

struct InkGrid {
    // Small text only. Outliers can still be rendered by DirectWrite.
    static constexpr int side=64, left=-16, top=-48;
    static constexpr DWORD maxBytes=8192;
    float area[side][side] = {};
    int x0=side, x1=0, y0=side, y1=0;
    bool fits=true;
    void piece(InkPoint p, InkPoint q, InkPoint r) {
        if (p.y==r.y) return;
        InkAxis x(p.x,q.x,r.x),y(p.y,q.y,r.y);
        int i0=(int)floorf(fminf(p.x,r.x))-left,i1=(int)ceilf(fmaxf(p.x,r.x))-left;
        int j0=(int)floorf(fminf(p.y,r.y))-top,j1=(int)ceilf(fmaxf(p.y,r.y))-top;
        if (i0<0 || i1>side || j0<0 || j1>side) { fits=false; return; }
        if (i0<x0) x0=i0;
        if (i1>x1) x1=i1;
        if (j0<y0) y0=j0;
        if (j1>y1) y1=j1;
        for (int j=j0;j<j1;++j) {
            float t=y.cross((float)(j+top)),u=y.cross((float)(j+top+1));
            float lo=fminf(t,u),hi=fmaxf(t,u);
            float row=(float)(j+top);
            float full=fminf(row+1,fmaxf(row,r.y))-fminf(row+1,fmaxf(row,p.y));
            for (int i=0;i<i0;++i) area[j][i]+=full;
            // Integral of x dy in this pixel plus the winding to its right.
            for (int i=i0;i<i1;++i) {
                float a=fminf(hi,fmaxf(lo,x.cross((float)(i+left))));
                float b=fminf(hi,fmaxf(lo,x.cross((float)(i+left+1))));
                float mid=.5f*(a+b),d=.5f*fabsf(a-b);
                float w=(x.a*mid+x.b)*mid+(x.first-(i+left+.5f))+.5f;
                float in=2*d*w*y.slope(mid)+(2*d*d*d/3)*(x.a*y.slope(mid)+2*y.a*x.slope(mid));
                float end=x.last>=x.first ? hi : lo;
                area[j][i]+=in+fabsf(end-b)*y.slope(.5f*(end+b));
            }
        }
    }
    // TrueType exterior contours run clockwise. Integrate in Rune's
    // positive font-space order to match rounding at half coverage.
    void add(InkPoint r, InkPoint q, InkPoint p) {
        auto cut=[](float x,float y,float z){
            return (y<x && y<z) || (y>x && y>z) ? (x-y)/(x-2*y+z) : 1.f;
        };
        float tx=cut(p.x,q.x,r.x),ty=cut(p.y,q.y,r.y);
        float first=fminf(tx,ty),last=fmaxf(tx,ty);
        auto split=[&](float t){
            auto u=between(p,q,t),v=between(q,r,t),w=between(u,v,t);
            piece(p,u,w);
            p=w;q=v;
        };
        if (first<1) split(first);
        if (last<1 && last>first) split((last-first)/(1-first));
        piece(p,q,r);
    }
    // Native grid fitting interpolates from exact ratios. Rune 4db55851
    // rune-font/src/hint/delta.rs rounds the IUP slope to 16.16 first.
    // Only reuse spans between flat runs when the entire native span
    // agrees with one interpolation in the original design coordinates.
    struct Knot { InkPoint p; int design, fit; bool control; };
    static void interpolate(Knot *points,int n) {
        int start=-1;
        for (int i=1;i<n;++i) {
            if (points[i-1].design!=points[i].design || points[i-1].fit!=points[i].fit) continue;
            int a=start, b=i-1;
            start=i;
            if (a<0 || b<=a+1) continue;
            auto lo=points[a], hi=points[b];
            if (lo.design>hi.design) { auto tmp=lo; lo=hi; hi=tmp; }
            int units=hi.design-lo.design;
            int64_t span=hi.fit-lo.fit;
            if (units<=0 || units>65535 || span<=0) continue;
            int k=a+1;
            for (;k<b;++k) {
                int d=points[k].design-lo.design;
                if (d<0 || d>units || (d*span+units/2)/units!=points[k].fit-lo.fit) break;
            }
            if (k<b) continue;
            int64_t slope=(span*65536+units/2)/units;
            for (k=a+1;k<b;++k) {
                int d=points[k].design-lo.design;
                int y=lo.fit+(int)((d*slope+32768)>>16);
                points[k].p.y+=(points[k].fit-y)/64.f;
            }
        }
    }
    bool decode(const BYTE *data,DWORD size,float phase,float glide,const BYTE *fine,float units) {
        // A face with 16-bit units per em and at least 1 ppem gives
        // at most 1024 design units per coordinate of the 64x outline.
        if (size>maxBytes || !(units>0 && units<=1024) || !isfinite(phase) || !isfinite(glide)) return false;
        constexpr int capacity=maxBytes/sizeof(POINTFX);
        Knot points[capacity];
        int n=0;
        auto read=[&](const POINTFX &point,bool control) {
            float x=point.x.value+point.x.fract/65536.f;
            float y=point.y.value+point.y.fract/65536.f;
            int design=0;
            if (fine) {
                auto wide=(const POINTFX *)(fine+((const BYTE *)&point-data));
                float corrected=floorf(wide->x.value+wide->x.fract/65536.f+.5f)/64;
                if (fabsf(corrected-x)<=.5f) x=corrected;
                design=(int)roundf((wide->y.value+wide->y.fract/65536.f)*units);
            }
            x+=phase;
            if (x<left || glide-y<top || x>=left+side || glide-y>=top+side || n>=capacity) return false;
            points[n++]={{x,glide-y},design,(int)roundf(y*64),control};
            return true;
        };
        for (DWORD at=0;at<size;) {
            n=0;
            if (size-at<sizeof(TTPOLYGONHEADER)) return false;
            auto h=(const TTPOLYGONHEADER *)(data+at);
            if (h->dwType!=TT_POLYGON_TYPE || h->cb>size-at || h->cb<sizeof(*h)) return false;
            if (fine && memcmp(fine+at,h,offsetof(TTPOLYGONHEADER,pfxStart))) return false;
            if (!read(h->pfxStart,false)) return false;
            DWORD end=at+h->cb;
            at+=sizeof(*h);
            while (at<end) {
                if (end-at<sizeof(TTPOLYCURVE)) return false;
                auto c=(const TTPOLYCURVE *)(data+at);
                if (fine && memcmp(fine+at,c,offsetof(TTPOLYCURVE,apfx))) return false;
                size_t bytes=offsetof(TTPOLYCURVE,apfx)+c->cpfx*sizeof(POINTFX);
                if (bytes>end-at || !c->cpfx) return false;
                bool quad=c->wType==TT_PRIM_QSPLINE;
                if (quad ? c->cpfx<2 : c->wType!=TT_PRIM_LINE) return false;
                auto src=(const POINTFX *)(data+at+offsetof(TTPOLYCURVE,apfx));
                for (int k=0;k<c->cpfx;++k)
                    if (!read(src[k],quad && k+1<c->cpfx)) return false;
                at+=(DWORD)bytes;
            }
            if (fine) interpolate(points,n);
            InkPoint p=points[0].p;
            for (int i=1;i<n;++i) {
                auto q=points[i].p;
                if (!points[i].control) {
                    add(p,between(p,q),q); p=q;
                } else {
                    if (i+1==n) return false;
                    auto next=points[i+1];
                    InkPoint v=next.control ? between(q,next.p) : next.p;
                    add(p,q,v); p=v;
                    if (!next.control) ++i;
                }
            }
            add(p,between(p,points[0].p),points[0].p);
        }
        return fits;
    }
};

static bool outlined(Surface *s, IDWriteFontFace *font, UINT16 glyph, float size, float phase, float glide,
                     Ink ink, float opacity, GlyphMask &mask, int penX=0, int penY=0) {
    alignas(DWORD) BYTE native[InkGrid::maxBytes], fine[InkGrid::maxBytes];
    DWORD used;
    bool refined;
    if (!face.outlines.read(font,glyph,size,native,sizeof(native),used,fine,refined)) return false;
    DWRITE_FONT_METRICS metrics;
    font->GetMetrics(&metrics);
    InkGrid grid;
    if (!grid.decode(native,used,phase,glide,refined ? fine : nullptr,metrics.designUnitsPerEm/(64*size))) return false;
    int w=grid.x1-grid.x0,h=grid.y1-grid.y0;
    ID2D1Bitmap *bitmap=nullptr;
    if (w>0 && h>0) {
        // Pack in place. The clipped output never advances ahead of its source.
        BYTE *bytes = reinterpret_cast<BYTE *>(grid.area);
        // The low 48 bits hold three 16-bit fractional channels.
        uint64_t detail = ink.detail & 0xffffffffffffull;
        auto channel = [&](int i) {
            return float((ink.rgb >> (8*i)) & 255) +
                (detail ? (int((detail >> (16*i)) & 65535)-32768)/65536.f : 0);
        };
        float r=channel(2), g=channel(1), b=channel(0);
        float exponent=inkExponent(r,g,b);
        for (int j=0;j<h;++j) for (int i=0;i<w;++i) {
            // Rune paints gliding outlines directly. At rest the atlas
            // quantizes coverage to R8 before applying the ink curve.
            float coverage=fminf(1,fabsf(grid.area[j+grid.y0][i+grid.x0]));
            // Retained translations bypass the atlas even at a pixel boundary.
            if (!glide && !(ink.detail & (1ull << 48))) coverage=nearbyintf(coverage*255)/255;
            float a=powf(coverage,exponent);
            if (s->group.data) {
                int x=penX+i+grid.x0+grid.left,y=penY+j+grid.y0+grid.top;
                const auto &clip=s->group.label;
                if (x+.5f>=clip.left && x+.5f<clip.right && y+.5f>=clip.top && y+.5f<clip.bottom)
                    s->group.over(x,y,{r,g,b,255},a);
                continue;
            }
            auto component = [&](float value) {
                float v = (ink.detail & (1ull << 49)) ? layerChannel(value/255*a)*opacity*255 : value*opacity*a;
                return (BYTE)nearbyintf(v);
            };
            auto pixel=bytes+(j*w+i)*4;
            pixel[0]=component(b);
            pixel[1]=component(g);
            pixel[2]=component(r);
            pixel[3]=component(255);
        }
        auto props=D2D1::BitmapProperties(D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,D2D1_ALPHA_MODE_PREMULTIPLIED));
        if (s->group.data) return true;
        if (FAILED(s->target->CreateBitmap(D2D1::SizeU(w,h),bytes,4*w,props,&bitmap))) return false;
    }
    if (s->group.data) return true;
    drop(mask.bitmap);drop(mask.font);font->AddRef();
    mask={font,bitmap,glyph,size,phase,glide,1,(float)(grid.x0+grid.left),(float)(grid.y0+grid.top),ink,opacity};
    return true;
}

static GlyphMask *glyphMask(Surface *s, IDWriteFontFace *font, UINT16 glyph, float size,
        float phase, float glide, float stretch, Ink ink, float opacity) {
    if (!s->masks) {
        s->masks = (GlyphMask *)HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,maskSlots*sizeof(GlyphMask));
        if (!s->masks) return nullptr;
    }
    auto &mask = s->masks[(glyph*37u + (unsigned)(phase*4) + ink.rgb*13u) % maskSlots];
    if (mask.font == font && mask.glyph == glyph && mask.size == size && mask.phase == phase &&
        mask.glide == glide && mask.stretch == stretch && mask.ink == ink && mask.opacity == opacity) return &mask;
    if (!face.unhinted && stretch == 1 && outlined(s,font,glyph,size,phase,glide,ink,opacity,mask)) return &mask;
    constexpr int sx = 16;
    int sy = stretch > 1 ? 4 : 1;
    float scale = stretch, shift = 0;
    bool mark = false;
    if (stretch > 1) fitGlyph(font,glyph,size,scale,shift,mark);
    DWRITE_MATRIX transform = {sx,0,0,scale*sy,phase*sx,(shift+glide)*sy};
    float advance = 0;
    DWRITE_GLYPH_OFFSET offset = {};
    DWRITE_GLYPH_RUN run = {font,size,1,&glyph,&advance,&offset,FALSE,0};
    IDWriteGlyphRunAnalysis *analysis = nullptr;
    if (FAILED(face.analysis->CreateGlyphRunAnalysis(&run,&transform,DWRITE_RENDERING_MODE_NATURAL_SYMMETRIC,
            DWRITE_MEASURING_MODE_NATURAL,DWRITE_GRID_FIT_MODE_ENABLED,DWRITE_TEXT_ANTIALIAS_MODE_GRAYSCALE,
            0,0,&analysis))) return nullptr;
    RECT r;
    auto type = DWRITE_TEXTURE_ALIASED_1x1;

    if (FAILED(analysis->GetAlphaTextureBounds(type,&r)) ||
        r.left > r.right || r.top > r.bottom || r.left < -64*sx || r.top < -64*sy ||
        r.right > 64*sx || r.bottom > 64*sy) {
        drop(analysis);
        return nullptr;
    }
    r.left = (LONG)floorf((float)r.left/sx)*sx;
    r.top = (LONG)floorf((float)r.top/sy)*sy;
    r.right = (LONG)ceilf((float)r.right/sx)*sx;
    r.bottom = (LONG)ceilf((float)r.bottom/sy)*sy;
    UINT32 w = (r.right-r.left)/sx, h = (r.bottom-r.top)/sy;
    UINT32 count = w*h*sx*sy;
    ID2D1Bitmap *bitmap = nullptr;
    if (w && h) {
        auto bytes = count <= 256*1024 ? (UINT8 *)HeapAlloc(GetProcessHeap(),0,count) : nullptr;
        if (!bytes || FAILED(analysis->CreateAlphaTexture(type,&r,bytes,count))) {
            if (bytes) HeapFree(GetProcessHeap(),0,bytes);
            drop(analysis);
            return nullptr;
        }
        if (mark) fitMark(bytes,h*sy,w*sx,sx,sy);
        // Collapse the samples in place. Every pixel starts with at least
        // 16 bytes, leaving room for four premultiplied output channels.
        unsigned rgb = ink.rgb << 8;
        float exponent = inkExponent(rgb>>24,(rgb>>16)&255,(rgb>>8)&255);
        for (UINT32 j=0; j<h; ++j) for (UINT32 i=0; i<w; ++i) {
            unsigned sum = 0;
            for (int v=0; v<sy; ++v)
                for (int u=0; u<sx; ++u) sum += bytes[((j*sy+v)*w+i)*sx+u];
            UINT8 *pixel = bytes+4*(j*w+i);
            unsigned alpha = (unsigned)roundf(255*powf(sum/(255.f*sx*sy),exponent)*opacity);
            pixel[0] = (((rgb>>8)&255)*alpha+127)/255;
            pixel[1] = (((rgb>>16)&255)*alpha+127)/255;
            pixel[2] = ((rgb>>24)*alpha+127)/255;
            pixel[3] = alpha;
        }
        auto props = D2D1::BitmapProperties(D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,D2D1_ALPHA_MODE_PREMULTIPLIED));
        s->target->CreateBitmap(D2D1::SizeU(w,h),bytes,w*4,props,&bitmap);
        HeapFree(GetProcessHeap(),0,bytes);
    }
    drop(analysis);
    if (count && !bitmap) return nullptr;
    drop(mask.bitmap); drop(mask.font);
    font->AddRef();
    mask = {font,bitmap,glyph,size,phase,glide,stretch,(float)r.left/sx,(float)r.top/sy,ink,opacity};
    return &mask;
}

// Borrow the layout's shaped run synchronously. Retain the bitmaps until
// Draw succeeds so a fallback run or cache collision cannot leave partial ink.
struct MaskRun final : IDWriteTextRenderer {
    struct Item { ID2D1Bitmap *bitmap; D2D1_RECT_F dest; };
    Item items[sizeof(Label::key)]{};
    UINT32 count = 0;
    // DirectWrite can return S_OK even when a callback declined a run.
    bool declined = false;
    HRESULT decline() { declined = true; return E_NOTIMPL; }
    Surface *surface;
    Ink ink;
    float opacity;
    float pixels, stretch;
    ~MaskRun() { for (UINT32 i=0; i<count; ++i) drop(items[i].bitmap); }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID id, void **out) noexcept override {
        if (id == __uuidof(IUnknown) || id == __uuidof(IDWritePixelSnapping) ||
            id == __uuidof(IDWriteTextRenderer)) { *out = this; return S_OK; }
        *out = nullptr;
        return E_NOINTERFACE;
    }
    ULONG STDMETHODCALLTYPE AddRef() noexcept override { return 1; }
    ULONG STDMETHODCALLTYPE Release() noexcept override { return 1; }
    HRESULT STDMETHODCALLTYPE IsPixelSnappingDisabled(void *, BOOL *v) noexcept override { *v = TRUE; return S_OK; }
    HRESULT STDMETHODCALLTYPE GetPixelsPerDip(void *, float *v) noexcept override { *v = pixels; return S_OK; }
    HRESULT STDMETHODCALLTYPE GetCurrentTransform(void *, DWRITE_MATRIX *m) noexcept override {
        *m = {1,0,0,1,0,0};
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE DrawUnderline(void *,float,float,const DWRITE_UNDERLINE *,IUnknown *) noexcept override { return decline(); }
    HRESULT STDMETHODCALLTYPE DrawStrikethrough(void *,float,float,const DWRITE_STRIKETHROUGH *,IUnknown *) noexcept override { return decline(); }
    HRESULT STDMETHODCALLTYPE DrawInlineObject(void *,float,float,IDWriteInlineObject *,BOOL,BOOL,IUnknown *) noexcept override { return decline(); }

    HRESULT STDMETHODCALLTYPE DrawGlyphRun(void *,float x,float y,DWRITE_MEASURING_MODE mode,
            const DWRITE_GLYPH_RUN *run,const DWRITE_GLYPH_RUN_DESCRIPTION *,IUnknown *) noexcept override {
        // A single glyph folds into its parent. A run of adjoining
        // glyph quads keeps the isolated layer (Rune instance.rs).
        if (opacity < 1 && run->glyphCount > 1) ink.detail |= 1ull << 49;
        if (mode != DWRITE_MEASURING_MODE_NATURAL || count || run->bidiLevel || run->isSideways || run->glyphCount > sizeof(Label::key) ||
            !run->glyphAdvances || !run->glyphOffsets) return decline();
        IDWriteFont *font = nullptr;
        if (FAILED(face.collection->GetFontFromFontFace(run->fontFace,&font))) return decline();
        drop(font);
        IDWriteFontFace2 *privateFace = nullptr;
        if (FAILED(run->fontFace->QueryInterface(IID_PPV_ARGS(&privateFace)))) return decline();
        bool color = privateFace->IsColorFont();
        drop(privateFace);
        if (color) return decline();
        float pen = x*pixels;
        for (UINT32 i=0; i<run->glyphCount; ++i) {
            float at = pen + run->glyphOffsets[i].advanceOffset*pixels;
            float vertical = (y-run->glyphOffsets[i].ascenderOffset)*pixels;
            // Bound both coordinates before grid conversion. A finite origin
            // can otherwise overflow and pass an invalid phase to the mask.
            if (!isfinite(at) || !isfinite(vertical) || fabsf(at) > 16777216 || fabsf(vertical) > 16777216)
                return decline();
            // Rune windows::glyph_x removes pen noise before quarter-pixel rounding.
            float snapped = floorf((roundf(at*256)+32)/64)*0.25f;
            float base = roundf(vertical*64)/64;
            if (surface->group.data) {
                GlyphMask unused{};
                if (face.unhinted || stretch!=1 || !outlined(surface,run->fontFace,run->glyphIndices[i],run->fontEmSize,
                    snapped-floorf(snapped),base-floorf(base),ink,1,unused,(int)floorf(snapped),(int)floorf(base))) return decline();
                ++count;
                pen+=run->glyphAdvances[i];
                continue;
            }
            auto mask = glyphMask(surface,run->fontFace,run->glyphIndices[i],run->fontEmSize*pixels,
                snapped-floorf(snapped),base-floorf(base),stretch,ink,opacity);
            if (!mask) return decline();
            if (mask->bitmap) {
                float left = floorf(snapped)+mask->left, top = floorf(base)+mask->top;
                auto size = mask->bitmap->GetPixelSize();
                mask->bitmap->AddRef();
                items[count++] = {mask->bitmap,D2D1::RectF(left/pixels,top/pixels,
                    (left+size.width)/pixels,(top+size.height)/pixels)};
            }
            pen += run->glyphAdvances[i]*pixels;
        }
        return S_OK;
    }
};

static bool drawMask(Surface *s, Label &slot, D2D1_POINT_2F origin, Ink ink, float stretch, float fade) {
    auto target = s->target;
    D2D1_MATRIX_3X2_F m;
    target->GetTransform(&m);
    if (m._11 != 1 || m._22 != 1 || m._12 || m._21 || m._31 || m._32) return false;
    float dpi, vertical;
    target->GetDpi(&dpi,&vertical);
    if (dpi != vertical || dpi <= 0 || slot.size*dpi/96 > 64) return false;
    MaskRun run;
    run.surface = s;
    run.ink = ink;
    run.opacity = fade;
    run.pixels = dpi/96;
    run.stretch = stretch;
    auto &g=s->group;
    if (g.data) {
        g.label=D2D1::RectF(origin.x,origin.y,origin.x+slot.w,origin.y+slot.h);
        memcpy(g.data+g.w*g.h,g.data,g.w*g.h*sizeof(*g.data));
    }
    if (FAILED(slot.layout->Draw(nullptr,&run,origin.x,origin.y)) || run.declined || !run.count) {
        if (g.data) memcpy(g.data,g.data+g.w*g.h,g.w*g.h*sizeof(*g.data));
        return false;
    }
    if (g.data) return true;

    target->PushAxisAlignedClip(D2D1::RectF(origin.x,origin.y,origin.x+slot.w,origin.y+slot.h),D2D1_ANTIALIAS_MODE_ALIASED);
    // Sample each device pixel once, even at fractional DPI scales.
    float opacity = s->brush->GetColor().a;
    for (UINT32 i=0; i<run.count; ++i)
        target->DrawBitmap(run.items[i].bitmap,&run.items[i].dest,opacity,D2D1_BITMAP_INTERPOLATION_MODE_NEAREST_NEIGHBOR);
    target->PopAxisAlignedClip();
    return true;
}

static void drawLabel(uint64_t hwnd, float x, float y, float w, float h,
        const char *bytes, size_t n, float size, uint32_t color, uint32_t weight, const float *tracking,
        uint64_t detail = 0, float fade = 1) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing || !n) return;
    s->brush->SetColor(rgba(color));
    if (face.collection) {
        // Rec. 709 luma of the encoded ink, independent of layer opacity.
        unsigned luma = 54*(color >> 24) + 183*((color >> 16)&255) + 19*((color >> 8)&255);
        auto params = face.params[luma >> 13];
        if (params != s->textParams) {
            s->target->SetTextAntialiasMode(D2D1_TEXT_ANTIALIAS_MODE_GRAYSCALE);
            s->target->SetTextRenderingParams(params);
            s->textParams = params;
        }
    }
    const auto flags = (D2D1_DRAW_TEXT_OPTIONS)(D2D1_DRAW_TEXT_OPTIONS_CLIP | D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT |
        (s->textParams ? D2D1_DRAW_TEXT_OPTIONS_NO_SNAP : 0));
    const auto origin = D2D1::Point2F(x, y);
    auto draw = [&](Label &label) {
        float baseline = label.baseline;
        float scale = 1;
        if (baseline > 0) {
            float dpiX, dpiY;
            s->target->GetDpi(&dpiX,&dpiY);
            float ppem = size*dpiY/96;
            if (ppem >= 6 && ppem <= 14) {
                // Small-type grid fit in 26.6 pixels, as in Inter's prep
                // program. Only lift the top, by at most an eighth.
                float height = roundf(face.roundHeight*ppem*64);
                float fitted = floorf((height+52)/64)*64;
                if (height > 0 && fitted > height) scale = fminf(fitted/height,1.125f);
            }
        }
        if (face.analysis && !systemFamily(weight) && drawMask(s,label,origin,
                Ink{detail,color>>8},scale,fade)) return;
        if (s->group.data) finishInkLayer(s,1);
        if (fade != 1) s->brush->SetColor(rgba((color & 0xffffff00u) | (unsigned)roundf(255*fade)));
        D2D1_MATRIX_3X2_F saved;
        if (scale > 1) {
            s->target->GetTransform(&saved);
            s->target->PushAxisAlignedClip(D2D1::RectF(x,y,x+w,y+h),D2D1_ANTIALIAS_MODE_ALIASED);
            s->target->SetTransform(D2D1::Matrix3x2F::Scale(1,scale,D2D1::Point2F(x,y+baseline))*saved);
        }
        s->target->DrawTextLayout(origin,label.layout,s->brush,flags);
        if (scale > 1) {
            s->target->SetTransform(saved);
            s->target->PopAxisAlignedClip();
        }
    };
    bool cache = bytes && n <= sizeof(Label::key);
    uint32_t hash = 0;
    if (cache) {
        hash = hashLabel(bytes, n, weight, size, w, h);
        for (auto slot = s->buckets[hash % labelSlots]; slot; slot = slot->next) {
            if (slot->hash == hash && slot->length == n && slot->weight == weight && slot->size == size &&
                slot->w == w && slot->h == h && slot->explicitTracking == (tracking != nullptr) &&
                (!tracking || slot->tracking == *tracking) && memcmp(slot->key, bytes, n) == 0) {
                slot->stamp = ++s->labelClock;
                draw(*slot);
                return;
            }
        }
    }
    Wide value(bytes, n);
    auto font = get_font(s, size, weight);
    if (!font || !value.ptr) { s->error = true; return; }
    bool rtl = rightToLeft(value);
    UINT32 mark = nextMarkedSpace(value);
    if (cache || face.collection || tracking || rtl || mark < value.len) {
        IDWriteTextLayout *layout = nullptr;
        if (SUCCEEDED(s->write->CreateTextLayout(value.ptr, value.len, font, w, h, &layout))) {
            applyFace(layout, size, weight);
            if (tracking) applyTracking(layout,*tracking);
            spaceMarks(layout,value,mark);
            if (rtl) alignRTL(layout);
            float baseline = face.unhinted && size <= 14 && !systemFamily(weight)
                ? fitBaseline(layout,value,h) : 0;
            Label temporary = {};
            Label *victim = cache ? cacheLabel(s, hash) : &temporary;
            victim->layout = layout;
            victim->baseline = baseline;
            victim->w = w; victim->h = h; victim->size = size;
            if (cache) {
                victim->length = (uint32_t)n;
                victim->weight = weight;
                victim->explicitTracking = tracking != nullptr;
                victim->tracking = tracking ? *tracking : 0.f;
                victim->stamp = ++s->labelClock;
                memcpy(victim->key, bytes, n);
            }
            draw(*victim);
            if (!cache) drop(layout);
            return;
        }
    }
    if (s->group.data) finishInkLayer(s,1);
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
    spaceMarks(layout,value,nextMarkedSpace(value));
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
