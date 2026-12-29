#pragma once
#include <stdint.h>
#include <stddef.h>

typedef struct SuiEvent {
    uint64_t window, key;
    uint32_t kind, modifiers;
    // delta is the WHEEL distance, or 1 on a host-reported KEY_DOWN repeat.
    float x, y, width, height, scale, delta;
} SuiEvent;

// Shaped insertion bar relative to the text box, in DIPs. No retained data.
typedef struct SuiCaret {
    float x, y, height;
} SuiCaret;

enum SuiKind {
    PAINT_FRAME = 1, REQUEST_CLOSE, POINTER_DOWN, POINTER_UP, POINTER_MOVE, WHEEL,
    KEY_DOWN, KEY_UP, TEXT_INPUT, FOCUS_IN, FOCUS_OUT, MENU, DROP_PATH, ACTIVATE,
    COMPOSING, CANCEL_POINTER, POINTER_LEAVE, IDLE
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
