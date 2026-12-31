// Included by render_win.cpp. Keep every device-dependent object on its HWND's
// drawing thread, and release it together with the Direct2D render target.
#include <wincodec.h>
#include "path_stream.h"

namespace {
constexpr WCHAR imageKey[] = L"SaltyUI.Render.WIC.v1";
constexpr uint64_t imageBudget = 24ull * 1024 * 1024; // 96 MiB of decoded BGRA pixels
constexpr size_t imageInitialCapacity = 32;
constexpr size_t imageMaxCapacity = 1024;
constexpr size_t maxDirWatches = 16;

struct FileStamp {
    FILETIME lastWrite;
    FILETIME created;
    uint64_t size;
    bool valid;
};

struct DirWatch {
    WCHAR *dirPath;
    size_t length, refs;
    HANDLE notify, parent;
    BY_HANDLE_FILE_INFORMATION id;
    uint64_t gen, incarnation, capturedGen;
    uint64_t polledFrame;
    ULONGLONG checkedAt;
};

struct ImageEntry {
    char *path;
    WCHAR *widePath;
    size_t length;
    ID2D1BitmapBrush *brush;
    UINT width, height;
    uint64_t stamp;
    uint64_t checkedFrame;
    int dirIndex;
    uint64_t checkedDirGen, incarnation;
    FileStamp file;
};

struct ImageCache {
    IWICImagingFactory *factory;
    uint64_t clock, pixels, revision;
    ImageEntry *entries;
    size_t capacity;
    size_t count;
    DirWatch dirs[maxDirWatches];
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

WCHAR *parentDirectory(const WCHAR *widePath, size_t &outLen) {
    outLen = 0;
    if (!widePath || !*widePath) return nullptr;
    DWORD need = GetFullPathNameW(widePath, 0, nullptr, nullptr);
    if (!need || need > 32768) return nullptr;
    auto full = (WCHAR *)HeapAlloc(GetProcessHeap(), 0, (size_t)need * sizeof(WCHAR));
    if (!full) return nullptr;
    WCHAR *filePart = nullptr;
    DWORD written = GetFullPathNameW(widePath, need, full, &filePart);
    if (!written || written >= need || !filePart || filePart <= full) {
        HeapFree(GetProcessHeap(), 0, full);
        return nullptr;
    }
    size_t dirLen = (size_t)(filePart - full);
    while (dirLen > 1 && full[dirLen - 1] == L'\\' &&
           !(dirLen == 3 && full[1] == L':')) {
        --dirLen;
    }
    full[dirLen] = 0;
    outLen = dirLen;
    return full;
}

void closeNotice(HANDLE &notice) {
    if (notice) FindCloseChangeNotification(notice);
    notice = nullptr;
}

bool readDirectoryId(const WCHAR *path, BY_HANDLE_FILE_INFORMATION &id) {
    HANDLE h = CreateFileW(path, 0, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           nullptr, OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS, nullptr);
    if (h == INVALID_HANDLE_VALUE) return false;
    bool valid = GetFileInformationByHandle(h, &id) && (id.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY);
    CloseHandle(h);
    return valid;
}

// A notification follows the directory object through a rename. Watch its
// parent too so a newly installed directory at the same path is visible.
void bindDirectory(DirWatch &d) {
    closeNotice(d.parent);
    closeNotice(d.notify);
    size_t length = 0;
    if (auto parent = parentDirectory(d.dirPath, length)) {
        d.parent = FindFirstChangeNotificationW(parent, FALSE, FILE_NOTIFY_CHANGE_DIR_NAME);
        if (d.parent == INVALID_HANDLE_VALUE) d.parent = nullptr;
        HeapFree(GetProcessHeap(), 0, parent);
    }
    d.notify = FindFirstChangeNotificationW(d.dirPath, FALSE,
        FILE_NOTIFY_CHANGE_FILE_NAME | FILE_NOTIFY_CHANGE_SIZE | FILE_NOTIFY_CHANGE_LAST_WRITE);
    if (d.notify == INVALID_HANDLE_VALUE) d.notify = nullptr;
    if (!readDirectoryId(d.dirPath, d.id)) closeNotice(d.notify);
    ++d.incarnation;
}

bool pollNotice(HANDLE &notice) {
    if (!notice) return false;
    DWORD state = WaitForSingleObject(notice, 0);
    if (state == WAIT_TIMEOUT) return false;
    if (state != WAIT_OBJECT_0 || !FindNextChangeNotification(notice)) closeNotice(notice);
    return true;
}

void pollDirWatch(DirWatch &d, uint64_t frameId) {
    if (d.polledFrame == frameId) return;
    d.polledFrame = frameId;
    bool changed = pollNotice(d.notify);
    // Recheck identity periodically for changes above the watched parent.
    // Without a parent watch, check once per active frame instead.
    ULONGLONG now = GetTickCount64();
    if (pollNotice(d.parent) || !d.parent || now - d.checkedAt >= 500) {
        d.checkedAt = now;
        BY_HANDLE_FILE_INFORMATION id = {};
        if (!d.notify || !readDirectoryId(d.dirPath, id) ||
            id.dwVolumeSerialNumber != d.id.dwVolumeSerialNumber ||
            id.nFileIndexHigh != d.id.nFileIndexHigh || id.nFileIndexLow != d.id.nFileIndexLow) {
            bindDirectory(d);
            changed = true;
        }
    }
    if (changed) ++d.gen;
}

int watchDirectory(ImageCache *cache, const WCHAR *widePath, uint64_t frameId) {
    size_t dirLen = 0;
    WCHAR *dir = parentDirectory(widePath, dirLen);
    if (!dir) return -1;
    int freeIndex = -1;
    for (size_t i = 0; i < maxDirWatches; ++i) {
        auto &d = cache->dirs[i];
        if (!d.refs) { freeIndex = (int)i; continue; }
        if (d.length == dirLen &&
            CompareStringOrdinal(d.dirPath, (int)d.length, dir, (int)dirLen, TRUE) == CSTR_EQUAL) {
            HeapFree(GetProcessHeap(), 0, dir);
            pollDirWatch(d, frameId);
            ++d.refs;
            return (int)i;
        }
    }
    if (freeIndex < 0) {
        HeapFree(GetProcessHeap(), 0, dir);
        return -1;
    }
    auto &d = cache->dirs[freeIndex];
    d.dirPath = dir;
    d.length = dirLen;
    d.refs = 1;
    d.polledFrame = frameId;
    d.checkedAt = GetTickCount64();
    bindDirectory(d);
    return freeIndex;
}

void releaseDirectory(ImageCache *cache, int index) {
    if (index < 0) return;
    auto &d = cache->dirs[index];
    if (--d.refs) return;
    closeNotice(d.notify);
    closeNotice(d.parent);
    HeapFree(GetProcessHeap(), 0, d.dirPath);
    d = {};
}

void discardImage(ImageCache *cache, ImageEntry &e) {
    if (e.brush) {
        ++cache->revision;
        releaseDirectory(cache, e.dirIndex);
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
        auto d = e.dirIndex < 0 ? nullptr : &cache->dirs[e.dirIndex];
        if (d) pollDirWatch(*d, s->frameId);
        if (e.checkedFrame != s->frameId &&
            (!d || !d->notify || e.checkedDirGen != d->gen || !e.file.valid)) {
            e.checkedFrame = s->frameId;
            FileStamp current = {};
            if (statFile(e.widePath, current)) {
                if (!sameStamp(e.file, current) || (d && d->incarnation != e.incarnation)) {
                    discardImage(cache, e);
                    break;
                }
                if (d) e.checkedDirGen = d->gen;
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
    // Pin the watch through makeRoom, which may evict its last older entry.
    int dirIndex = watchDirectory(cache, widePath, s->frameId);
    UINT w = 0, h = 0;
    FileStamp fileStamp = {};
    s->unstableImageFrame = s->frameId;
    ++cache->revision;
    auto brush = uploadImage(s, cache, widePath, w, h, fileStamp);
    if (!brush) {
        releaseDirectory(cache, dirIndex);
        HeapFree(GetProcessHeap(), 0, widePath);
        return nullptr;
    }
    auto owned = (char *)HeapAlloc(GetProcessHeap(), 0, n);
    if (!owned) {
        releaseDirectory(cache, dirIndex);
        drop(brush);
        HeapFree(GetProcessHeap(), 0, widePath);
        return nullptr;
    }
    memcpy(owned, bytes, n);
    ImageEntry *slot = findEmptySlot(cache);
    if (!slot) {
        releaseDirectory(cache, dirIndex);
        drop(brush);
        HeapFree(GetProcessHeap(), 0, owned);
        HeapFree(GetProcessHeap(), 0, widePath);
        return nullptr;
    }
    cache->pixels += (uint64_t)w * h;
    ++cache->count;
    auto d = dirIndex < 0 ? nullptr : &cache->dirs[dirIndex];
    *slot = {owned, widePath, n, brush, w, h, ++cache->clock, s->frameId, dirIndex,
             d ? d->gen : 0, d ? d->incarnation : 0, fileStamp};
    return slot;
}

ID2D1PathGeometry *makeVector(Surface *s, const char *p, size_t n) {
    ID2D1PathGeometry *path = nullptr;
    ID2D1GeometrySink *sink = nullptr;
    if (FAILED(s->d2d->CreatePathGeometry(&path))) return nullptr;
    if (FAILED(path->Open(&sink))) { drop(path); return nullptr; }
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
    if (FAILED(sink->Close()) || !valid) drop(path);
    drop(sink);
    return path;
}

void paintVector(Surface *s, const char *p, size_t n, uint32_t fill, uint32_t stroke, float width,
                 ID2D1Brush *ramp = nullptr) {
    if (!p || !n) return;
    // Reuse small contours across frames. A hash collision only evicts an
    // entry. The complete owned command stream must match before drawing.
    Contour *slot = nullptr;
    if (n <= sizeof(Contour::key)) {
        uint32_t hash = hashBytes(p, n);
        slot = &s->contours[(hash ^ (hash >> 16)) % ARRAYSIZE(s->contours)];
    }
    ID2D1PathGeometry *path;
    if (slot && slot->path && slot->length == n && memcmp(slot->key, p, n) == 0) {
        path = slot->path;
    } else {
        path = makeVector(s, p, n);
        if (!path) return;
        if (slot) {
            drop(slot->path);
            slot->path = path;
            memcpy(slot->key, p, n);
            slot->length = n;
        }
    }
    if (ramp ? width == 0 : (fill & 255) != 0) {
        if (!ramp) s->brush->SetColor(rgba(fill));
        s->target->FillGeometry(path, ramp ? ramp : s->brush);
    }
    if ((ramp || (stroke & 255)) && width > 0) {
        if (!s->roundStroke) {
            auto props = D2D1::StrokeStyleProperties(D2D1_CAP_STYLE_ROUND, D2D1_CAP_STYLE_ROUND,
                             D2D1_CAP_STYLE_ROUND, D2D1_LINE_JOIN_ROUND);
            s->d2d->CreateStrokeStyle(props, nullptr, 0, &s->roundStroke);
        }
        if (!ramp) s->brush->SetColor(rgba(stroke));
        s->target->DrawGeometry(path, ramp ? ramp : s->brush, width, s->roundStroke);
    }
    if (!slot) drop(path);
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

// The legacy render target interpolates straight RGB. Subdivide only the
// translucent spans to approximate premultiplied interpolation on both the
// HWND and WIC paths. A transparent endpoint takes its visible neighbor's hue.
static HRESULT makeStops(Surface *s, const D2D1_GRADIENT_STOP *stops, size_t count,
                         ID2D1GradientStopCollection **out) {
    D2D1_GRADIENT_STOP expanded[SUI_MAX_STOPS * 16];
    UINT32 used = 0;
    for (size_t i = 1; i < count; ++i) {
        auto a = stops[i-1], b = stops[i];
        auto x = a.color, y = b.color;
        if (x.a == 0) a.color = {y.r, y.g, y.b, 0};
        if (y.a == 0) b.color = {x.r, x.g, x.b, 0};
        if (i == 1 || x.a == 0) expanded[used++] = a;
        if (x.a != y.a && x.a > 0 && y.a > 0 && b.position > a.position) {
            for (int j = 1; j < 16; ++j) {
                float t = j/16.f, u = x.a*(1-t), v = y.a*t, alpha = u+v;
                expanded[used++] = {a.position+(b.position-a.position)*t,
                    {(x.r*u+y.r*v)/alpha,(x.g*u+y.g*v)/alpha,(x.b*u+y.b*v)/alpha,alpha}};
            }
        }
        expanded[used++] = b;
    }
    return s->target->CreateGradientStopCollection(expanded, used, out);
}

// One opaque copy per surface, capped at 16 MiB. BLOOD checks the paint
// stream. The backend checks the target and resources behind image paths.
extern "C" uint32_t sui_render_backdrop(uint64_t hwnd, uint32_t save) {
    auto s = surface(hwnd);
    if (!s || !s->drawing || s->error || s->depth || s->skippedLayers ||
        s->unstableImageFrame == s->frameId) return 0;
    auto size = s->target->GetPixelSize();
    auto format = s->target->GetPixelFormat();
    if ((uint64_t)size.width * size.height > 4194304 ||
        format.alphaMode != D2D1_ALPHA_MODE_IGNORE || format.format != DXGI_FORMAT_B8G8R8A8_UNORM) return 0;
    float dx, dy;
    s->target->GetDpi(&dx, &dy);
    if (s->backdrop) {
        float bx, by;
        s->backdrop->GetDpi(&bx, &by);
        auto old = s->backdrop->GetPixelSize();
        if (bx != dx || by != dy || size.width != old.width || size.height != old.height)
            drop(s->backdrop);
    }
    auto cache = (ImageCache *)GetPropW((HWND)(uintptr_t)hwnd, imageKey);
    auto revision = cache ? cache->revision : 0;
    if (!save && (!s->backdrop || s->backdropFrame + 1 != s->frameId ||
                  revision != s->imageRevision)) return 0;
    if (cache) {
        for (auto &d : cache->dirs) {
            if (!d.refs) continue;
            pollDirWatch(d, s->frameId);
            if (!d.notify || (!save && d.gen != d.capturedGen)) return 0;
            if (save) d.capturedGen = d.gen;
        }
    }
    if (save) {
        if (!s->backdrop && FAILED(s->target->CreateBitmap(size, nullptr, 0,
                D2D1::BitmapProperties(format, dx, dy), &s->backdrop))) return 0;
        if (FAILED(s->backdrop->CopyFromRenderTarget(nullptr, s->target, nullptr))) {
            drop(s->backdrop);
            return 0;
        }
        s->imageRevision = revision;
    } else {
        s->target->DrawBitmap(s->backdrop, nullptr, 1.f, D2D1_BITMAP_INTERPOLATION_MODE_NEAREST_NEIGHBOR);
    }
    s->backdropFrame = s->frameId;
    return 1;
}

extern "C" void sui_render_premium(uint64_t hwnd, uint32_t kind, float x, float y, float w, float h,
        const char *bytes, size_t n, uint32_t a, uint32_t b, float radius, float width) {
    Surface *s = surface(hwnd);
    if (!s || !s->drawing || !(w > 0 && h > 0)) return;
    const auto r = D2D1::RoundedRect(D2D1::RectF(x, y, x + w, y + h), radius, radius);
    // A device-aligned rectangular clip has no partial pixels. Blending a
    // whole layer first would round the row wash and glyph together. The
    // scene pairs each opener with the same geometry and transform.
    if ((kind == 12 || kind == 13) && !radius && width == 1 && !s->scaledLayers && !s->skippedLayers) {
        float dx, dy;
        s->target->GetDpi(&dx,&dy);
        D2D1::Matrix3x2F transform;
        s->target->GetTransform(&transform);
        auto aligned = [](float v) { return v == floorf(v); };
        if (transform.IsIdentity() && aligned(x*dx/96) && aligned((x+w)*dx/96) &&
            aligned(y*dy/96) && aligned((y+h)*dy/96)) {
            if (kind == 12) sui_render_clip(hwnd,x,y,w,h);
            else sui_render_unclip(hwnd);
            return;
        }
    }
    // Keep the usual layer as a fallback on unsupported surfaces or runs.
    const bool finishInk=kind==20;
    if (kind==19) {
        beginInkLayer(s,x,y,w,h);
        kind=9;
        w=1;
    } else if (finishInk) kind=10;
    if (kind == 18) {
        drawBox(hwnd,x,y,w,h,a,radius,width,b);
    } else if ((kind & 255) == 16) {
        if (width > 0 && width <= 1 && (kind >> 30) == 0) {
            uint64_t detail = (uint64_t(kind >> 20) << 40) | (uint64_t(a & 255) << 32) | b;
            drawLabel(hwnd,x,y,w,h,bytes,n,radius,a | 255u,(kind >> 8) & 4095,nullptr,detail,width);
        }
    } else if (kind == 11) {
        drawLabel(hwnd,x,y,w,h,bytes,n,radius,a,b,&width);
    } else if (kind == 9 || kind == 12) {
        auto params = D2D1::LayerParameters();
        params.opacity = width;
        // A popped layer can be reused by a sibling or on the next frame.
        // Nested groups must never share the same active layer.
        ID2D1Layer *scratch = nullptr;
        auto &layer = s->layerDepth < ARRAYSIZE(s->layers) ? s->layers[s->layerDepth] : scratch;
        if (s->skippedLayers || (!layer && FAILED(s->target->CreateLayer(nullptr, &layer)))) {
            ++s->skippedLayers;
            s->error = true;
            return;
        }
        ID2D1RoundedRectangleGeometry *mask = nullptr;
        if (kind == 12) {
            if (FAILED(s->d2d->CreateRoundedRectangleGeometry(r,&mask))) {
                drop(scratch);
                ++s->skippedLayers;
                s->error = true;
                return;
            }
            params.geometricMask = mask;
        }
        s->target->PushLayer(params, layer);
        ++s->layerDepth;
        drop(mask);
        if (kind == 9 && w != 1.f) {
            D2D1::Matrix3x2F m;
            s->target->GetTransform(&m);
            s->target->SetTransform(D2D1::Matrix3x2F::Scale(w,w,D2D1::Point2F(x,y)) * m);
            ++s->scaledLayers;
        }
        drop(scratch);
    } else if (kind == 10 || kind == 13) {
        if (s->skippedLayers) --s->skippedLayers;
        else if (!s->layerDepth) s->error = true;
        else {
            if (kind == 10 && w != 1.f && s->scaledLayers) {
                D2D1::Matrix3x2F m;
                s->target->GetTransform(&m);
                if (--s->scaledLayers) {
                    s->target->SetTransform(D2D1::Matrix3x2F::Scale(1.f/w,1.f/w,D2D1::Point2F(x,y)) * m);
                } else s->target->SetTransform(D2D1::Matrix3x2F::Identity());
            }
            s->target->PopLayer();
            --s->layerDepth;
        }
        if (finishInk) finishInkLayer(s,width);
    } else if (kind == 14) {
        if (!valid_pixels(bytes,n,a,b)) return;
        ID2D1Bitmap *bitmap = nullptr;
        ID2D1BitmapBrush *brush = nullptr;
        auto props = D2D1::BitmapProperties(D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM,
            D2D1_ALPHA_MODE_PREMULTIPLIED),96.f,96.f);
        if (SUCCEEDED(s->target->CreateBitmap(D2D1::SizeU(a,b),bytes,a*4,&props,&bitmap)) &&
            SUCCEEDED(s->target->CreateBitmapBrush(bitmap,&brush))) {
            auto p = image_pose(kind,a,b,width,w,h,(float)a,(float)b);
            brush->SetTransform(D2D1::Matrix3x2F(p.scale,0,0,p.scale,x+p.x,y+p.y));
            s->target->FillRoundedRectangle(r,brush);
        }
        drop(brush);
        drop(bitmap);
    } else if (kind == 1 || kind == 15) {
        auto image = findImage(s, (HWND)(uintptr_t)hwnd, bytes, n);
        if (!image || image->dirIndex < 0 || !image->file.valid) s->unstableImageFrame = s->frameId;
        if (!image) return;
        auto p = image_pose(kind,a,b,width,w,h,(float)image->width,(float)image->height);
        image->brush->SetTransform(D2D1::Matrix3x2F(p.scale,0,0,p.scale,x+p.x,y+p.y) *
            D2D1::Matrix3x2F::Rotation(p.angle * 57.2957795f, D2D1::Point2F(x+w*.5f,y+h*.5f)));
        s->target->FillRoundedRectangle(r, image->brush);
    } else if (kind == 2 || kind == 3) {
        D2D1_GRADIENT_STOP stops[2] = {{0.f, rgba(a)}, {1.f, rgba(b)}};
        ID2D1GradientStopCollection *colors = nullptr;
        ID2D1LinearGradientBrush *brush = nullptr;
        auto props = D2D1::LinearGradientBrushProperties(D2D1::Point2F(x,y),
                        kind == 2 ? D2D1::Point2F(x+w,y) : D2D1::Point2F(x,y+h));
        if (SUCCEEDED(makeStops(s, stops, 2, &colors)) &&
            SUCCEEDED(s->target->CreateLinearGradientBrush(props, colors, &brush)))
            s->target->FillRoundedRectangle(r, brush);
        drop(brush);
        drop(colors);
    } else if (kind == 4) paintVector(s, bytes, n, a, b, width);
    else if (kind >= 5 && kind <= 8) {
        bool vector = kind >= 7;
        if (vector && a >= n) return;
        uint32_t type = vector ? kind - 2 : kind;
        SuiRamp ramp;
        if (!read_ramp(bytes, vector ? a : n, type, &ramp)) return;
        D2D1_GRADIENT_STOP stops[SUI_MAX_STOPS];
        for (size_t i = 0; i < ramp.count; ++i)
            stops[i] = {ramp.stops[i].position, rgba(ramp.stops[i].color)};
        ID2D1GradientStopCollection *colors = nullptr;
        if (FAILED(makeStops(s, stops, ramp.count, &colors))) return;
        const float *p = ramp.point;
        ID2D1LinearGradientBrush *linear = nullptr;
        ID2D1RadialGradientBrush *radial = nullptr;
        ID2D1Brush *brush = nullptr;
        if (type == 5) {
            auto props = D2D1::LinearGradientBrushProperties(D2D1::Point2F(p[0], p[1]),
                                                             D2D1::Point2F(p[2], p[3]));
            if (SUCCEEDED(s->target->CreateLinearGradientBrush(props, colors, &linear))) brush = linear;
        } else {
            auto props = D2D1::RadialGradientBrushProperties(D2D1::Point2F(p[0], p[1]),
                D2D1::Point2F(p[4] - p[0], p[5] - p[1]), p[2], p[3]);
            if (SUCCEEDED(s->target->CreateRadialGradientBrush(props, colors, &radial))) brush = radial;
        }
        if (brush) {
            if (vector) paintVector(s, bytes + a, n - a, 0, 0, width, brush);
            else if (width > 0) s->target->DrawRoundedRectangle(r, brush, width);
            else s->target->FillRoundedRectangle(r, brush);
        }
        drop(brush);
        drop(colors);
    }
}
