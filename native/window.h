#pragma once
#include <stdint.h>
#include <stddef.h>

typedef struct SuiEvent {
    uint64_t window, key;
    // On secondary POINTER_DOWN, modifier bit 3 requests Windows menu repost.
    // On KEY_DOWN and KEY_UP, bit 4 denotes Super on GTK and Win32.
    // On POINTER_DOWN, bit 5 marks a touchscreen source.
    uint32_t kind, modifiers;
    // WHEEL uses key = 1 for a precise device, otherwise 0.
    // COMPOSING uses 1 + the UTF-8 cursor offset, or 0 for the end.
    // delta is the WHEEL distance, or 1 on a host-reported KEY_DOWN repeat.
    float x, y, width, height, scale, delta;
} SuiEvent;

// Shaped insertion bar relative to the text box, in DIPs. No retained data.
typedef struct SuiCaret {
    float x, y, height;
} SuiCaret;

// Geometry only. The caller borrows both arrays for one complete line.
// Each backend also validates UTF-8 before it shapes the text.
static inline int sui_cursor_request(const char *s, size_t n, float size,
        const uint64_t *offsets, size_t count, float *positions, size_t capacity) {
    if ((!s && n) || n > INT32_MAX || !(size > 0 && size <= 100000) ||
        !offsets || !positions || !count || count > capacity || count > n + 1 ||
        offsets[0] || offsets[count-1] != n) return 0;
    for (size_t i = 1; i < count; ++i) {
        uint64_t at = offsets[i];
        if (at <= offsets[i-1] || at > n || (at < n && ((unsigned char)s[at] & 192) == 128)) return 0;
    }
    for (size_t i = 0; i < n; ++i)
        if (!s[i] || s[i] == '\n' || s[i] == '\r') return 0;
    return 1;
}

// Count UTF-16 units between two validated UTF-8 boundaries in one pass.
static inline uint32_t sui_utf16_units(const char *s, size_t first, size_t end) {
    uint32_t units = 0;
    for (size_t i = first; i < end; ++i) {
        unsigned char b = (unsigned char)s[i];
        if ((b & 192) != 128) units += b >= 240 ? 2 : 1;
    }
    return units;
}

// SemanticEntry in src/services.blood. Both input slices are borrowed for one publish.
typedef struct SemanticEntry {
    uint64_t key;
    uint32_t role, state;
    float x, y, width, height;
} SemanticEntry;

enum SuiRole {
    SUI_BUTTON = 1, SUI_TEXT, SUI_EDITOR, SUI_CHECKBOX, SUI_LIST, SUI_LIST_ITEM,
    SUI_LINK, SUI_SLIDER, SUI_WINDOW, SUI_RADIO_GROUP, SUI_RADIO, SUI_MENU,
    SUI_MENU_ITEM, SUI_CHECK_MENU_ITEM, SUI_COMBOBOX, SUI_MENU_BAR, SUI_RADIO_MENU_ITEM,
    SUI_TABLE, SUI_TABLE_ROW, SUI_COLUMN_HEADER, SUI_TREE, SUI_TREE_ITEM, SUI_GRID,
    SUI_GRID_CELL, SUI_SPIN_BUTTON, SUI_GROUP, SUI_TABLE_CELL, SUI_DIALOG, SUI_ALERT_DIALOG, SUI_SWITCH,
    SUI_TAB, SUI_TAB_LIST, SUI_TAB_PANEL, SUI_STATUS, SUI_ALERT, SUI_REGION, SUI_TOOLBAR, SUI_PROGRESS_BAR,
    SUI_NOTE, SUI_DESCRIPTION_LIST, SUI_TERM, SUI_DEFINITION
};

enum { SUI_OFFSCREEN = 1024, SUI_INDETERMINATE = 2048, SUI_MASKED = 4096, SUI_BUSY = 8192 };

// Masked inputs publish only their label, never a value or even its length.
static inline int sui_valid_value(const SemanticEntry *item, size_t length) {
    return !(item->state & SUI_MASKED) ||
        (item->role == SUI_EDITOR && !(item->state & 128) && !length);
}

static inline int sui_live(const SemanticEntry *item) {
    return item->role == SUI_STATUS || item->role == SUI_ALERT;
}

static inline int sui_selectable(const SemanticEntry *item) {
    return !(item->state & 2) && (item->role == SUI_LIST_ITEM || item->role == SUI_TABLE_ROW ||
        item->role == SUI_TREE_ITEM || item->role == SUI_GRID_CELL || item->role == SUI_TAB);
}

static inline int sui_actionable(const SemanticEntry *item) {
    if (item->state & (2 | 256 | SUI_OFFSCREEN)) return 0;
    switch (item->role) {
        case SUI_BUTTON: case SUI_CHECKBOX: case SUI_SWITCH: case SUI_COLUMN_HEADER: case SUI_LINK:
        case SUI_RADIO: case SUI_MENU_ITEM: case SUI_CHECK_MENU_ITEM:
        case SUI_COMBOBOX: case SUI_RADIO_MENU_ITEM: return 1;
        default: return sui_selectable(item);
    }
}

enum SuiKind {
    PAINT_FRAME = 1, REQUEST_CLOSE, POINTER_DOWN, POINTER_UP, POINTER_MOVE, WHEEL,
    KEY_DOWN, KEY_UP, TEXT_INPUT, FOCUS_IN, FOCUS_OUT, MENU, DROP_PATH, ACTIVATE,
    COMPOSING, CANCEL_POINTER, POINTER_LEAVE, IDLE,
    // SELECT_TEXT uses the editor key and a UTF-8 JSON array of three unsigned
    // integers, the published revision and the anchor and caret byte offsets.
    SELECT_TEXT,
    // Slider key, delta +1/-1 for a logical step or 0 for an absolute value in x.
    ADJUST_RANGE,
    // Plain external text with drop coordinates. Never an IME commit.
    DROP_TEXT,
    // Node key and UTF-8 JSON containing the frame revision and signed action id.
    CUSTOM_ACTION,
    // GTK logical frame and client origins, client size, monitor and work rectangles, state.
    WINDOW_PLACEMENT
};

#ifdef _WIN32
#define SUI_MSG_ACTIVATE (0x8000u + 51u)
#define SUI_MSG_FOCUS_TARGET (0x8000u + 52u)
#ifdef __cplusplus
extern "C" {
#endif
void sui_render_release(uint64_t hwnd);
void sui_render_invalidate_text(uint64_t hwnd);
int64_t sui_accessibility_get(uint64_t hwnd, uint64_t wparam, int64_t lparam);
void sui_accessibility_clear(uint64_t hwnd);
void sui_accessibility_focus(uint64_t hwnd);
#ifdef __cplusplus
}
#endif
#endif
