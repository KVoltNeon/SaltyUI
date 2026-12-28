// Included by render_win.cpp. Keep every device-dependent object on its HWND's
// drawing thread, and release it together with the Direct2D render target.
#include <wincodec.h>
#include "path_stream.h"

namespace {
constexpr WCHAR imageKey[] = L"SaltyUI.Render.WIC.v1";
constexpr uint64_t imageBudget = 24ull * 1024 * 1024; // 96 MiB of decoded BGRA pixels
constexpr size_t imageInitialCapacity = 32;
constexpr size_t imageMaxCapacity = 1024;

struct FileStamp {
    FILETIME lastWrite;
    FILETIME created;
    uint64_t size;
    bool valid;
};

struct ImageEntry {
    char *path;
    WCHAR *widePath;
    size_t length;
    ID2D1BitmapBrush *brush;
    UINT width, height;
    uint64_t stamp;
    uint64_t checkedFrame;
    FileStamp file;
};

struct ImageCache {
    IWICImagingFactory *factory;
    uint64_t clock, pixels;
    ImageEntry *entries;
    size_t capacity;
    size_t count;
};

bool statFile(const WCHAR *widePath, FileStamp &out) {
    WIN32_FILE_ATTRIBUTE_DATA data = {};
    if (!widePath || !GetFileAttributesExW(widePath, GetFileExInfoStandard, &data)) {
        out = {};
        return false;
    }
    out.lastWrite = data.ftLastWriteTime;
    out.created = data.ftCreationTime;
    out.size = ((uint64_t)data.nFileSizeHigh << 32) | data.nFileSizeLow;
    out.valid = true;
    return true;
}

bool sameStamp(const FileStamp &a, const FileStamp &b) {
    return a.valid && b.valid &&
           a.size == b.size &&
           a.lastWrite.dwLowDateTime == b.lastWrite.dwLowDateTime &&
           a.lastWrite.dwHighDateTime == b.lastWrite.dwHighDateTime &&
           a.created.dwLowDateTime == b.created.dwLowDateTime &&
           a.created.dwHighDateTime == b.created.dwHighDateTime;
}

void discardImage(ImageCache *cache, ImageEntry &e) {
    if (e.brush) {
        cache->pixels -= (uint64_t)e.width * e.height;
        if (cache->count) --cache->count;
    }
    drop(e.brush);
    if (e.path) HeapFree(GetProcessHeap(), 0, e.path);
    if (e.widePath) HeapFree(GetProcessHeap(), 0, e.widePath);
    e = {};
}

ImageEntry *findEmptySlot(ImageCache *cache) {
    for (size_t i = 0; i < cache->capacity; ++i)
        if (!cache->entries[i].brush) return &cache->entries[i];
    return nullptr;
}

bool growCache(ImageCache *cache) {
    if (cache->capacity >= imageMaxCapacity) return false;
    size_t nextCap = cache->capacity ? cache->capacity * 2 : imageInitialCapacity;
    if (nextCap > imageMaxCapacity) nextCap = imageMaxCapacity;
    auto next = (ImageEntry *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, nextCap * sizeof(ImageEntry));
    if (!next) return false;
    if (cache->entries) {
        memcpy(next, cache->entries, cache->capacity * sizeof(ImageEntry));
        HeapFree(GetProcessHeap(), 0, cache->entries);
    }
    cache->entries = next;
    cache->capacity = nextCap;
    return true;
}

bool evictOldest(ImageCache *cache) {
    ImageEntry *oldest = nullptr;
    for (size_t i = 0; i < cache->capacity; ++i) {
        auto &e = cache->entries[i];
        if (e.brush && (!oldest || e.stamp < oldest->stamp)) oldest = &e;
    }
    if (!oldest) return false;
    discardImage(cache, *oldest);
    return true;
}

bool makeRoom(ImageCache *cache, uint64_t neededPixels) {
    if (neededPixels > imageBudget) return false;
    while (cache->pixels + neededPixels > imageBudget) {
        if (!evictOldest(cache)) return false;
    }
    if (!findEmptySlot(cache) && !growCache(cache)) {
        if (!evictOldest(cache)) return false;
    }
    return true;
}

ImageCache *images(HWND hwnd) {
    auto cache = (ImageCache *)GetPropW(hwnd, imageKey);
    if (cache) return cache;
    cache = (ImageCache *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(ImageCache));
    if (!cache) return nullptr;
    cache->entries = (ImageEntry *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY,
                                             imageInitialCapacity * sizeof(ImageEntry));
    if (!cache->entries ||
        FAILED(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER,
                                IID_PPV_ARGS(&cache->factory))) ||
        !SetPropW(hwnd, imageKey, cache)) {
        drop(cache->factory);
        if (cache->entries) HeapFree(GetProcessHeap(), 0, cache->entries);
        HeapFree(GetProcessHeap(), 0, cache);
        return nullptr;
    }
    cache->capacity = imageInitialCapacity;
    return cache;
}

// Release the decoder and its file handle before returning the uploaded bitmap.
// Evict LRU entries before allocating decoded pixels or uploading to Direct2D
// so resident cached bitmaps stay within imageBudget.
ID2D1BitmapBrush *uploadImage(Surface *s, ImageCache *cache, const WCHAR *path,
                              UINT &w, UINT &h, FileStamp &stamp) {
    IWICBitmapDecoder *decoder = nullptr;
    IWICBitmapFrameDecode *frame = nullptr;
    IWICFormatConverter *converter = nullptr;
    ID2D1Bitmap *bitmap = nullptr;
    ID2D1BitmapBrush *brush = nullptr;
    GUID format = {};
    // A source pixel is always one DIP before the cover transform, regardless
    // of any printer resolution encoded in PNG or JPEG metadata.
    auto props = D2D1::BitmapProperties(D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,
                                       D2D1_ALPHA_MODE_PREMULTIPLIED), 96.f, 96.f);
    const UINT limit = s->target->GetMaximumBitmapSize();
    statFile(path, stamp);
    if (SUCCEEDED(cache->factory->CreateDecoderFromFilename(path, nullptr, GENERIC_READ,
                                                            WICDecodeMetadataCacheOnDemand, &decoder)) &&
        SUCCEEDED(decoder->GetContainerFormat(&format)) &&
        (IsEqualGUID(format, GUID_ContainerFormatPng) || IsEqualGUID(format, GUID_ContainerFormatJpeg)) &&
        SUCCEEDED(decoder->GetFrame(0, &frame)) && SUCCEEDED(frame->GetSize(&w, &h)) &&
        w && h && w <= limit && h <= limit && (uint64_t)w * h <= imageBudget &&
        SUCCEEDED(cache->factory->CreateFormatConverter(&converter)) &&
        SUCCEEDED(converter->Initialize(frame, GUID_WICPixelFormat32bppPBGRA, WICBitmapDitherTypeNone,
                                        nullptr, 0, WICBitmapPaletteTypeCustom)) &&
        makeRoom(cache, (uint64_t)w * h)) {
        // CreateBitmapFromWicBitmap can retain its WIC input and lock the file.
        // Upload owned pixels instead so the cache has no decoder dependency.
        const UINT pitch = w * 4, size = pitch * h;
        auto pixels = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
        if (pixels) {
            if (SUCCEEDED(converter->CopyPixels(nullptr, pitch, size, pixels)) &&
                SUCCEEDED(s->target->CreateBitmap(D2D1::SizeU(w, h), pixels, pitch, &props, &bitmap)))
                s->target->CreateBitmapBrush(bitmap, &brush);
            HeapFree(GetProcessHeap(), 0, pixels);
        }
    }
    drop(bitmap);
    drop(converter);
    drop(frame);
    drop(decoder);
    return brush;
}

ImageEntry *findImage(Surface *s, HWND hwnd, const char *bytes, size_t n) {
    if (!bytes || !n || n > 131068 || memchr(bytes, 0, n)) return nullptr;
    auto cache = images(hwnd);
    if (!cache) return nullptr;
    for (size_t i = 0; i < cache->capacity; ++i) {
        auto &e = cache->entries[i];
        if (!e.brush || e.length != n || memcmp(bytes, e.path, n) != 0) continue;
        if (e.checkedFrame != s->frameId) {
            e.checkedFrame = s->frameId;
            FileStamp current = {};
            if (statFile(e.widePath, current) && !sameStamp(e.file, current)) {
                discardImage(cache, e);
                break;
            }
        }
        e.stamp = ++cache->clock;
        return &e;
    }
    Wide value(bytes, n);
    if (!value.ptr || !value.len || value.len > 32767) return nullptr;
    auto widePath = (WCHAR *)HeapAlloc(GetProcessHeap(), 0, (value.len + 1) * sizeof(WCHAR));
    if (!widePath) return nullptr;
    memcpy(widePath, value.ptr, value.len * sizeof(WCHAR));
    widePath[value.len] = 0;
    UINT w = 0, h = 0;
    FileStamp fileStamp = {};
    auto brush = uploadImage(s, cache, widePath, w, h, fileStamp);
    if (!brush) {
        HeapFree(GetProcessHeap(), 0, widePath);
        return nullptr;
    }
    auto owned = (char *)HeapAlloc(GetProcessHeap(), 0, n);
    if (!owned) {
        drop(brush);
        HeapFree(GetProcessHeap(), 0, widePath);
        return nullptr;
    }
    memcpy(owned, bytes, n);
    ImageEntry *slot = findEmptySlot(cache);
    if (!slot) {
        drop(brush);
        HeapFree(GetProcessHeap(), 0, owned);
        HeapFree(GetProcessHeap(), 0, widePath);
        return nullptr;
    }
    cache->pixels += (uint64_t)w * h;
    ++cache->count;
    *slot = {owned, widePath, n, brush, w, h, ++cache->clock, s->frameId, fileStamp};
    return slot;
}

void paintVector(Surface *s, const char *p, size_t n, uint32_t fill, uint32_t stroke, float width) {
    if (!p || !n) return;
    ID2D1PathGeometry *path = nullptr;
    ID2D1GeometrySink *sink = nullptr;
    if (FAILED(s->d2d->CreatePathGeometry(&path))) return;
    if (FAILED(path->Open(&sink))) { drop(path); return; }
    sink->SetFillMode(D2D1_FILL_MODE_ALTERNATE);
    bool figure = false, valid = true;
    size_t offset = 0;
    while (offset < n) {
        float pts[6];
        const int op = next_segment(p, n, &offset, pts);
        if (op == 'Z' && figure) {
            sink->EndFigure(D2D1_FIGURE_END_CLOSED);
            figure = false;
            continue;
        }
        if (!op || (!figure && op != 'M')) { valid = false; break; }
        const auto a = D2D1::Point2F(pts[0], pts[1]);
        if (op == 'M') {
            if (figure) sink->EndFigure(D2D1_FIGURE_END_OPEN);
            sink->BeginFigure(a, D2D1_FIGURE_BEGIN_FILLED);
            figure = true;
        } else if (op == 'L') sink->AddLine(a);
        else if (op == 'C') sink->AddBezier(D2D1::BezierSegment(
            a, D2D1::Point2F(pts[2], pts[3]), D2D1::Point2F(pts[4], pts[5])));
        else { valid = false; break; }
    }
    if (figure) sink->EndFigure(D2D1_FIGURE_END_OPEN);
    if (SUCCEEDED(sink->Close()) && valid) {
        if (fill & 255) {
            s->brush->SetColor(rgba(fill));
            s->target->FillGeometry(path, s->brush);
        }
        if ((stroke & 255) && width > 0) {
            ID2D1StrokeStyle *style = nullptr;
            auto props = D2D1::StrokeStyleProperties(D2D1_CAP_STYLE_ROUND, D2D1_CAP_STYLE_ROUND,
                             D2D1_CAP_STYLE_ROUND, D2D1_LINE_JOIN_ROUND);
            s->d2d->CreateStrokeStyle(props, nullptr, 0, &style);
            s->brush->SetColor(rgba(stroke));
            s->target->DrawGeometry(path, s->brush, width, style);
            drop(style);
        }
    }
    drop(sink);
    drop(path);
}
}

extern "C" void sui_premium_reset_bitmaps(uint64_t hwnd) {
    auto cache = (ImageCache *)GetPropW((HWND)(uintptr_t)hwnd, imageKey);
    if (!cache) return;
    for (size_t i = 0; i < cache->capacity; ++i) discardImage(cache, cache->entries[i]);
    cache->pixels = 0;
    cache->count = 0;
}

extern "C" void sui_premium_release(uint64_t hwnd) {
    auto cache = (ImageCache *)RemovePropW((HWND)(uintptr_t)hwnd, imageKey);
    if (!cache) return;
    for (size_t i = 0; i < cache->capacity; ++i) discardImage(cache, cache->entries[i]);
    if (cache->entries) HeapFree(GetProcessHeap(), 0, cache->entries);
    drop(cache->factory);
    HeapFree(GetProcessHeap(), 0, cache);
}

extern "C" void sui_render_premium(uint64_t hwnd, uint32_t kind, float x, float y, float w, float h,
        const char *bytes, size_t n, uint32_t a, uint32_t b, float radius, float width) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing || !(w > 0 && h > 0)) return;
    const auto r = D2D1::RoundedRect(D2D1::RectF(x, y, x + w, y + h), radius, radius);
    if (kind == 1) {
        auto image = findImage(s, (HWND)(uintptr_t)hwnd, bytes, n);
        if (!image) return;
        float sx = w / image->width, sy = h / image->height;
        float k = sx > sy ? sx : sy;
        image->brush->SetTransform(D2D1::Matrix3x2F(k, 0, 0, k,
            x + (w - image->width * k) * .5f, y + (h - image->height * k) * .5f));
        s->target->FillRoundedRectangle(r, image->brush);
    } else if (kind == 2 || kind == 3) {
        D2D1_GRADIENT_STOP stops[2] = {{0.f, rgba(a)}, {1.f, rgba(b)}};
        ID2D1GradientStopCollection *colors = nullptr;
        ID2D1LinearGradientBrush *brush = nullptr;
        auto props = D2D1::LinearGradientBrushProperties(D2D1::Point2F(x,y),
                        kind == 2 ? D2D1::Point2F(x+w,y) : D2D1::Point2F(x,y+h));
        if (SUCCEEDED(s->target->CreateGradientStopCollection(stops, 2, &colors)) &&
            SUCCEEDED(s->target->CreateLinearGradientBrush(props, colors, &brush)))
            s->target->FillRoundedRectangle(r, brush);
        drop(brush);
        drop(colors);
    } else if (kind == 4) paintVector(s, bytes, n, a, b, width);
}
