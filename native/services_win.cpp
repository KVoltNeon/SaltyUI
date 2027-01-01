// Win32 bindings for src/services.blood. All entries run on the owning UI
// thread. Inputs are borrowed only for the duration of each call.
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <commdlg.h>
#include <ole2.h>
#include <oleacc.h>
#include <stdint.h>
#include <limits.h>
#include <wchar.h>
#include "window.h"

namespace {
HWND owner(uint64_t handle) {
    HWND hwnd = reinterpret_cast<HWND>(handle);
    return hwnd && GetWindowThreadProcessId(hwnd, nullptr) == GetCurrentThreadId() ? hwnd : nullptr;
}

uint64_t utf8(const wchar_t *text, size_t len, char *out, size_t cap) {
    if (!len || len > INT_MAX) return 0;
    int bytes = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text, (int)len, nullptr, 0, nullptr, nullptr);
    if (!bytes || (size_t)bytes > cap) return bytes;
    return WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text, (int)len, out, bytes, nullptr, nullptr);
}

BSTR utf16(const char *text, size_t len) {
    if (!len) return SysAllocStringLen(nullptr, 0);
    if (len > INT_MAX) return nullptr;
    int units = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, (int)len, nullptr, 0);
    if (!units) return nullptr;
    BSTR wide = SysAllocStringLen(nullptr, units);
    if (wide && !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, (int)len, wide, units)) {
        SysFreeString(wide);
        return nullptr;
    }
    return wide;
}
}

extern "C" uint64_t sui_clipboard_read(uint64_t handle, char *out, size_t cap) {
    HWND hwnd = owner(handle);
    if (!hwnd || !OpenClipboard(hwnd)) return 0;
    uint64_t count = 0;
    HANDLE data = GetClipboardData(CF_UNICODETEXT);
    const wchar_t *text = data ? (const wchar_t *)GlobalLock(data) : nullptr;
    if (text) {
        size_t limit = GlobalSize(data) / sizeof(wchar_t);
        // Never scan beyond the clipboard allocation, including malformed data.
        const wchar_t *end = wmemchr(text, 0, limit);
        if (end) count = utf8(text, end - text, out, cap);
        GlobalUnlock(data);
    }
    CloseClipboard();
    return count;
}

extern "C" uint32_t sui_clipboard_write(uint64_t handle, const char *text, size_t len) {
    HWND hwnd = owner(handle);
    if (!hwnd || (len && memchr(text, 0, len))) return 0;
    BSTR wide = utf16(text, len);
    if (!wide) return 0;
    size_t bytes = SysStringByteLen(wide) + sizeof(wchar_t);
    HGLOBAL block = GlobalAlloc(GMEM_MOVEABLE, bytes);
    void *ptr = block ? GlobalLock(block) : nullptr;
    if (ptr) {
        memcpy(ptr, wide, bytes);
        GlobalUnlock(block);
    }
    SysFreeString(wide);
    if (ptr && OpenClipboard(hwnd)) {
        if (EmptyClipboard() && SetClipboardData(CF_UNICODETEXT, block)) {
            CloseClipboard();
            return 1; // System owns the allocation from now on.
        }
        CloseClipboard();
    }
    if (block) GlobalFree(block);
    return 0;
}

extern "C" uint64_t sui_file_dialog(uint64_t handle, uint32_t save, char *out, size_t cap) {
    HWND hwnd = owner(handle);
    if (!hwnd) return 0;
    wchar_t *path = (wchar_t *)LocalAlloc(LPTR, 32768 * sizeof(wchar_t));
    if (!path) return 0;
    OPENFILENAMEW dialog = {};
    dialog.lStructSize = sizeof(dialog);
    dialog.hwndOwner = hwnd;
    dialog.lpstrFile = path;
    dialog.nMaxFile = 32768;
    dialog.lpstrFilter = L"All files\0*.*\0";
    dialog.Flags = OFN_EXPLORER | OFN_NOCHANGEDIR | OFN_PATHMUSTEXIST |
                   (save ? OFN_OVERWRITEPROMPT : OFN_FILEMUSTEXIST);
    BOOL chosen = save ? GetSaveFileNameW(&dialog) : GetOpenFileNameW(&dialog);
    uint64_t count = chosen ? utf8(path, wcslen(path), out, cap) : 0;
    LocalFree(path);
    return count;
}

extern "C" uint32_t sui_context_menu(uint64_t handle, const char *labels, size_t len) {
    HWND hwnd = owner(handle);
    POINT cursor;
    if (!hwnd || !len || !GetCursorPos(&cursor)) return 0;
    HMENU menu = CreatePopupMenu();
    if (!menu) return 0;
    size_t start = 0;
    uint32_t index = 0;
    while (start < len && index < UINT_MAX) {
        const char *end = (const char *)memchr(labels + start, 0, len - start);
        if (!end) break;
        size_t size = end - (labels + start);
        BSTR label = utf16(labels + start, size);
        if (!label) break;
        BOOL ok = AppendMenuW(menu, size ? MF_STRING : MF_SEPARATOR, ++index, label);
        SysFreeString(label);
        if (!ok) break;
        start += size + 1;
    }
    uint32_t result = 0;
    if (start == len) {
        result = TrackPopupMenuEx(menu, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON,
                                  cursor.x, cursor.y, hwnd, nullptr);
    }
    DestroyMenu(menu);
    return result;
}

namespace {
// The window owns one reference to the apartment-bound MSAA provider.
// Simple child IDs are positions in the current snapshot. Events delivered
// back to BLOOD always carry the stable element key instead.
const wchar_t ACCESSIBLE_PROP[] = L"SaltyUI.IAccessible.v1";
static_assert(sizeof(SemanticEntry) == 32, "BLOOD semantic layout mismatch");
struct Child {
    SemanticEntry data;
    BSTR name;
    BSTR value;
};

void free_children(Child *children, long count) {
    if (!children) return;
    for (long i = 0; i < count; ++i) {
        SysFreeString(children[i].name);
        SysFreeString(children[i].value);
    }
    LocalFree(children);
}

const long roles[] = { ROLE_SYSTEM_CLIENT, ROLE_SYSTEM_PUSHBUTTON, ROLE_SYSTEM_STATICTEXT,
    ROLE_SYSTEM_TEXT, ROLE_SYSTEM_CHECKBUTTON, ROLE_SYSTEM_LIST, ROLE_SYSTEM_LISTITEM,
    ROLE_SYSTEM_LINK, ROLE_SYSTEM_SLIDER, ROLE_SYSTEM_WINDOW, ROLE_SYSTEM_GROUPING,
    ROLE_SYSTEM_RADIOBUTTON, ROLE_SYSTEM_MENUPOPUP, ROLE_SYSTEM_MENUITEM, ROLE_SYSTEM_MENUITEM,
    ROLE_SYSTEM_COMBOBOX, ROLE_SYSTEM_MENUBAR, ROLE_SYSTEM_MENUITEM,
    ROLE_SYSTEM_TABLE, ROLE_SYSTEM_ROW, ROLE_SYSTEM_COLUMNHEADER, ROLE_SYSTEM_OUTLINE, ROLE_SYSTEM_OUTLINEITEM,
    ROLE_SYSTEM_TABLE, ROLE_SYSTEM_CELL, ROLE_SYSTEM_SPINBUTTON, ROLE_SYSTEM_GROUPING, ROLE_SYSTEM_CELL,
    ROLE_SYSTEM_DIALOG, ROLE_SYSTEM_ALERT, ROLE_SYSTEM_CHECKBUTTON,
    ROLE_SYSTEM_PAGETAB, ROLE_SYSTEM_PAGETABLIST, ROLE_SYSTEM_PROPERTYPAGE,
    ROLE_SYSTEM_STATUSBAR, ROLE_SYSTEM_ALERT, ROLE_SYSTEM_GROUPING, ROLE_SYSTEM_TOOLBAR, ROLE_SYSTEM_PROGRESSBAR,
    ROLE_SYSTEM_GROUPING, ROLE_SYSTEM_LIST, ROLE_SYSTEM_STATICTEXT, ROLE_SYSTEM_STATICTEXT };
static_assert(ARRAYSIZE(roles) == SUI_DEFINITION + 1, "Missing MSAA role");

class Accessible final : public IAccessible {
    LONG refs = 1;
    HWND hwnd;
    Child *children = nullptr;
    long count = 0;
    long focused = 0;
    bool queried = false;

    bool valid(VARIANT id) const {
        return hwnd && id.vt == VT_I4 && id.lVal >= 0 && id.lVal <= count;
    }
    static HRESULT number(VARIANT *out, long value) {
        out->vt = VT_I4;
        out->lVal = value;
        return S_OK;
    }
    static HRESULT missing(BSTR *out) {
        if (!out) return E_POINTER;
        *out = nullptr;
        return S_FALSE;
    }
    static HRESULT string(BSTR *out, const wchar_t *value) {
        if (!out) return E_POINTER;
        if (!value || !*value) return missing(out);
        *out = SysAllocString(value);
        return *out ? S_OK : E_OUTOFMEMORY;
    }
    static LONG round_px(float v) {
        return (LONG)(v >= 0.f ? v + 0.5f : v - 0.5f);
    }
    bool actionable(long id) const {
        return id && sui_actionable(&children[id - 1].data);
    }
    bool focusable(long id) const {
        if (!id) return false;
        const auto &data = children[id - 1].data;
        if (data.state & SUI_OFFSCREEN) return false;
        if (data.role == SUI_COLUMN_HEADER) return sui_actionable(&data);
        return !(data.state & 2) && data.role != SUI_TEXT && data.role != SUI_RADIO_GROUP &&
               data.role != SUI_MENU && data.role != SUI_MENU_BAR &&
               data.role != SUI_GRID && data.role != SUI_GROUP && data.role != SUI_TABLE_CELL &&
               data.role != SUI_DIALOG && data.role != SUI_ALERT_DIALOG &&
               data.role != SUI_TAB_LIST && data.role != SUI_TAB_PANEL &&
               !sui_live(&data) && data.role != SUI_REGION && data.role != SUI_TOOLBAR && data.role != SUI_PROGRESS_BAR &&
               data.role != SUI_NOTE && data.role != SUI_DESCRIPTION_LIST &&
               data.role != SUI_TERM && data.role != SUI_DEFINITION;
    }
    RECT bounds(long id) const {
        RECT area = {};
        if (!id) {
            GetClientRect(hwnd, &area);
        } else {
            UINT dpi = GetDpiForWindow(hwnd);
            float scale = dpi ? dpi / 96.f : 1.f;
            const auto &item = children[id - 1].data;
            area = { round_px(item.x * scale), round_px(item.y * scale),
                round_px((item.x + item.width) * scale), round_px((item.y + item.height) * scale) };
        }
        MapWindowPoints(hwnd, nullptr, (POINT *)&area, 2);
        return area;
    }
public:
    // Placement construction in storage owned by the COM object. The ABI needs
    // no C++ standard library, including its compiler-specific <new> header.
    static void *operator new(size_t, void *storage) noexcept { return storage; }
    explicit Accessible(HWND handle) : hwnd(handle) {}
    void disconnect() {
        hwnd = nullptr;
        free_children(children, count);
        children = nullptr;
        count = focused = 0;
        queried = false;
    }
    void mark_queried() { queried = true; }
    void replace(Child *next, long size) {
        bool reorder = size != count;
        long focus = 0;
        for (long i = 0; i < size; ++i) {
            if (!reorder && (next[i].data.key != children[i].data.key ||
                             next[i].data.role != children[i].data.role)) reorder = true;
            if (next[i].data.state & 1) focus = i + 1;
        }
        long oldFocus = focused, oldCount = count;
        Child *old = children;
        children = next;
        count = size;
        focused = focus;
        // Preserve precise changes for a single child and for keyboard focus.
        // Bulk motion gets one client notification instead of a burst per row.
        long moved = 0;
        bool focusMoved = false;
        bool trackBounds = queried && !reorder && IsWinEventHookInstalled(EVENT_OBJECT_LOCATIONCHANGE);
        if (reorder) NotifyWinEvent(EVENT_OBJECT_REORDER, hwnd, OBJID_CLIENT, CHILDID_SELF);
        else for (long i = 0; i < size; ++i) {
            if (wcscmp(next[i].name, old[i].name))
                NotifyWinEvent(EVENT_OBJECT_NAMECHANGE, hwnd, OBJID_CLIENT, i + 1);
            if (wcscmp(next[i].value, old[i].value))
                NotifyWinEvent(EVENT_OBJECT_VALUECHANGE, hwnd, OBJID_CLIENT, i + 1);
            if (next[i].data.state != old[i].data.state)
                NotifyWinEvent(EVENT_OBJECT_STATECHANGE, hwnd, OBJID_CLIENT, i + 1);
            if (trackBounds &&
                (next[i].data.x != old[i].data.x || next[i].data.y != old[i].data.y ||
                next[i].data.width != old[i].data.width || next[i].data.height != old[i].data.height)) {
                if (i + 1 == focus) focusMoved = true;
                else moved = moved ? -1 : i + 1;
            }
        }
        for (long i = 0; i < size; ++i) {
            if (!sui_live(&next[i].data)) continue;
            long j = reorder ? 0 : i;
            while (j < oldCount && old[j].data.key != next[i].data.key) ++j;
            if (j < oldCount && old[j].data.role == next[i].data.role &&
                !wcscmp(next[i].name, old[j].name) && !wcscmp(next[i].value, old[j].value)) continue;
#ifdef EVENT_OBJECT_LIVEREGIONCHANGED
            NotifyWinEvent(EVENT_OBJECT_LIVEREGIONCHANGED, hwnd, OBJID_CLIENT, i + 1);
#else
            if (next[i].data.role == SUI_ALERT) NotifyWinEvent(EVENT_SYSTEM_ALERT, hwnd, OBJID_CLIENT, i + 1);
#endif
        }
        if (moved) NotifyWinEvent(EVENT_OBJECT_LOCATIONCHANGE, hwnd, OBJID_CLIENT,
                                  moved > 0 ? moved : CHILDID_SELF);
        if (focusMoved) NotifyWinEvent(EVENT_OBJECT_LOCATIONCHANGE, hwnd, OBJID_CLIENT, focus);
        if ((reorder || oldFocus != focus) && GetFocus() == hwnd)
            NotifyWinEvent(EVENT_OBJECT_FOCUS, hwnd, OBJID_CLIENT, focus);
        free_children(old, oldCount);
    }
    void notify_focus() const {
        if (hwnd && focused > 0 && GetFocus() == hwnd)
            NotifyWinEvent(EVENT_OBJECT_FOCUS, hwnd, OBJID_CLIENT, focused);
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid, void **out) override {
        if (!out) return E_POINTER;
        *out = nullptr;
        if (iid != IID_IUnknown && iid != IID_IDispatch && iid != IID_IAccessible) return E_NOINTERFACE;
        *out = static_cast<IAccessible *>(this);
        AddRef();
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return InterlockedIncrement(&refs); }
    ULONG STDMETHODCALLTYPE Release() override {
        LONG left = InterlockedDecrement(&refs);
        if (!left) {
            disconnect();
            this->~Accessible();
            LocalFree(this);
        }
        return left;
    }
    HRESULT STDMETHODCALLTYPE GetTypeInfoCount(UINT *out) override {
        if (!out) return E_POINTER;
        *out = 0;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetTypeInfo(UINT, LCID, ITypeInfo **) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE GetIDsOfNames(REFIID, LPOLESTR *, UINT, LCID, DISPID *) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE Invoke(DISPID, REFIID, LCID, WORD, DISPPARAMS *, VARIANT *, EXCEPINFO *, UINT *) override {
        return E_NOTIMPL;
    }
    HRESULT STDMETHODCALLTYPE get_accParent(IDispatch **out) override {
        if (!out) return E_POINTER;
        *out = nullptr;
        if (!hwnd) return S_FALSE;
        return AccessibleObjectFromWindow(hwnd, OBJID_WINDOW, IID_IDispatch, (void **)out);
    }
    HRESULT STDMETHODCALLTYPE get_accChildCount(long *out) override {
        if (!out) return E_POINTER;
        *out = count;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE get_accChild(VARIANT id, IDispatch **out) override {
        if (!out) return E_POINTER;
        *out = nullptr;
        return valid(id) ? S_FALSE : E_INVALIDARG;
    }
    HRESULT STDMETHODCALLTYPE get_accName(VARIANT id, BSTR *out) override {
        if (!valid(id)) return E_INVALIDARG;
        if (id.lVal) return string(out, children[id.lVal - 1].name);
        wchar_t title[512] = {};
        GetWindowTextW(hwnd, title, 512);
        return string(out, title);
    }
    HRESULT STDMETHODCALLTYPE get_accValue(VARIANT id, BSTR *out) override {
        if (!valid(id)) return E_INVALIDARG;
        return id.lVal ? string(out, children[id.lVal - 1].value) : missing(out);
    }
    HRESULT STDMETHODCALLTYPE get_accDescription(VARIANT, BSTR *out) override { return missing(out); }
    HRESULT STDMETHODCALLTYPE get_accHelp(VARIANT, BSTR *out) override { return missing(out); }
    HRESULT STDMETHODCALLTYPE get_accKeyboardShortcut(VARIANT, BSTR *out) override { return missing(out); }
    HRESULT STDMETHODCALLTYPE get_accHelpTopic(BSTR *out, VARIANT, long *topic) override {
        if (topic) *topic = 0;
        return missing(out);
    }
    HRESULT STDMETHODCALLTYPE get_accRole(VARIANT id, VARIANT *out) override {
        if (!out) return E_POINTER;
        if (!valid(id)) return E_INVALIDARG;
        return number(out, id.lVal ? roles[children[id.lVal - 1].data.role] : ROLE_SYSTEM_CLIENT);
    }
    HRESULT STDMETHODCALLTYPE get_accState(VARIANT id, VARIANT *out) override {
        if (!out) return E_POINTER;
        if (!valid(id)) return E_INVALIDARG;
        long state = 0;
        if (id.lVal) {
            const auto &item = children[id.lVal - 1].data;
            if (item.state & 2) state |= STATE_SYSTEM_UNAVAILABLE;
            else if (focusable(id.lVal)) state |= STATE_SYSTEM_FOCUSABLE;
            if (item.state & 4) state |= STATE_SYSTEM_CHECKED;
            if (item.state & 64) state |= STATE_SYSTEM_MIXED;
            if (item.state & 256) state |= STATE_SYSTEM_READONLY;
            if (item.state & SUI_MASKED) state |= STATE_SYSTEM_PROTECTED;
            if (item.state & SUI_BUSY) state |= STATE_SYSTEM_BUSY;
            if (item.state & 512) state |= STATE_SYSTEM_MULTISELECTABLE;
            if (item.state & SUI_OFFSCREEN) state |= STATE_SYSTEM_OFFSCREEN;
            if (item.state & 8) state |= STATE_SYSTEM_SELECTED;
            if (item.state & 16) state |= STATE_SYSTEM_EXPANDED;
            if (item.state & 32) state |= STATE_SYSTEM_COLLAPSED;
            if (sui_selectable(&item))
                state |= STATE_SYSTEM_SELECTABLE;
        }
        if (focused == id.lVal && GetFocus() == hwnd) state |= STATE_SYSTEM_FOCUSED;
        return number(out, state);
    }
    HRESULT STDMETHODCALLTYPE get_accFocus(VARIANT *out) override {
        if (!out) return E_POINTER;
        VariantInit(out);
        return hwnd && GetFocus() == hwnd ? number(out, focused) : S_FALSE;
    }
    HRESULT STDMETHODCALLTYPE get_accSelection(VARIANT *out) override {
        if (!out) return E_POINTER;
        VariantInit(out);
        return S_FALSE;
    }
    HRESULT STDMETHODCALLTYPE get_accDefaultAction(VARIANT id, BSTR *out) override {
        if (!valid(id)) return E_INVALIDARG;
        return actionable(id.lVal) ? string(out, L"Activate") : missing(out);
    }
    HRESULT STDMETHODCALLTYPE accSelect(long flags, VARIANT id) override {
        if (!valid(id)) return E_INVALIDARG;
        if (!(flags & SELFLAG_TAKEFOCUS)) return S_FALSE;
        HWND target = hwnd;
        if (id.lVal == 0) {
            SetFocus(target);
            return hwnd == target && GetFocus() == target ? S_OK : E_FAIL;
        }
        if (!focusable(id.lVal)) return E_INVALIDARG;
        WPARAM key = (WPARAM)children[id.lVal - 1].data.key;
        SetFocus(target);
        if (hwnd != target || GetFocus() != target) return E_FAIL;
        return PostMessageW(target, SUI_MSG_FOCUS_TARGET, key, 0) ? S_OK : E_FAIL;
    }
    HRESULT STDMETHODCALLTYPE accLocation(long *x, long *y, long *w, long *h, VARIANT id) override {
        if (!x || !y || !w || !h) return E_POINTER;
        if (!valid(id)) return E_INVALIDARG;
        RECT rect = bounds(id.lVal);
        *x = rect.left; *y = rect.top;
        *w = rect.right - rect.left; *h = rect.bottom - rect.top;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE accNavigate(long dir, VARIANT id, VARIANT *out) override {
        if (!out) return E_POINTER;
        VariantInit(out);
        if (!valid(id)) return E_INVALIDARG;
        if (!id.lVal && count && dir == NAVDIR_FIRSTCHILD) return number(out, 1);
        if (!id.lVal && count && dir == NAVDIR_LASTCHILD) return number(out, count);
        if (id.lVal && id.lVal < count && dir == NAVDIR_NEXT) return number(out, id.lVal + 1);
        if (id.lVal > 1 && dir == NAVDIR_PREVIOUS) return number(out, id.lVal - 1);
        return S_FALSE;
    }
    HRESULT STDMETHODCALLTYPE accHitTest(long x, long y, VARIANT *out) override {
        if (!out) return E_POINTER;
        VariantInit(out);
        if (!hwnd) return S_FALSE;
        RECT rect = bounds(0);
        if (!PtInRect(&rect, { x, y })) return S_FALSE;
        for (long id = count; id; --id) {
            rect = bounds(id);
            if (PtInRect(&rect, { x, y })) return number(out, id);
        }
        return number(out, CHILDID_SELF);
    }
    HRESULT STDMETHODCALLTYPE accDoDefaultAction(VARIANT id) override {
        if (!valid(id) || !actionable(id.lVal)) return E_INVALIDARG;
        return PostMessageW(hwnd, SUI_MSG_ACTIVATE, (WPARAM)children[id.lVal - 1].data.key, 0) ? S_OK : E_FAIL;
    }
    HRESULT STDMETHODCALLTYPE put_accName(VARIANT, BSTR) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE put_accValue(VARIANT, BSTR) override { return E_NOTIMPL; }
};
}

extern "C" uint32_t sui_accessibility_publish(uint64_t handle, const SemanticEntry *entries,
        size_t count, const char *bytes, size_t len) {
    HWND hwnd = owner(handle);
    if (!hwnd || count > LONG_MAX || count > len / 2 || (count && (!entries || !bytes))) return 0;
    Child *next = count ? (Child *)LocalAlloc(LPTR, count * sizeof(Child)) : nullptr;
    if (count && !next) return 0;
    size_t pos = 0;
    for (size_t i = 0; i < count; ++i) {
        next[i].data = entries[i];
        if (entries[i].role >= ARRAYSIZE(roles)) { free_children(next, (long)count); return 0; }
        for (int part = 0; part < 2; ++part) {
            const char *end = (const char *)memchr(bytes + pos, 0, len - pos);
            if (!end || (part && !sui_valid_value(&entries[i],end - (bytes + pos)))) {
                free_children(next, (long)count);
                return 0;
            }
            BSTR text = utf16(bytes + pos, end - (bytes + pos));
            if (!text) { free_children(next, (long)count); return 0; }
            (part ? next[i].value : next[i].name) = text;
            pos = (size_t)(end - bytes) + 1;
        }
    }
    if (pos != len) { free_children(next, (long)count); return 0; }
    auto *provider = (Accessible *)GetPropW(hwnd, ACCESSIBLE_PROP);
    if (!provider) {
        void *storage = LocalAlloc(LPTR, sizeof(Accessible));
        if (!storage) { free_children(next, (long)count); return 0; }
        provider = new(storage) Accessible(hwnd);
        if (!SetPropW(hwnd, ACCESSIBLE_PROP, provider)) {
            provider->Release();
            free_children(next, (long)count);
            return 0;
        }
    }
    provider->replace(next, (long)count);
    return 1;
}

extern "C" int64_t sui_accessibility_get(uint64_t handle, uint64_t wparam, int64_t lparam) {
    if ((LONG)lparam != (LONG)OBJID_CLIENT) return 0;
    auto *provider = (Accessible *)GetPropW((HWND)handle, ACCESSIBLE_PROP);
    if (!provider) return 0;
    provider->mark_queried();
    return LresultFromObject(IID_IAccessible, wparam, provider);
}

extern "C" void sui_accessibility_clear(uint64_t handle) {
    auto *provider = (Accessible *)RemovePropW((HWND)handle, ACCESSIBLE_PROP);
    if (provider) {
        provider->disconnect();
        CoDisconnectObject(static_cast<IAccessible *>(provider), 0);
        provider->Release();
    }
}

extern "C" void sui_accessibility_focus(uint64_t handle) {
    auto *provider = (Accessible *)GetPropW((HWND)(uintptr_t)handle, ACCESSIBLE_PROP);
    if (provider) provider->notify_focus();
}
