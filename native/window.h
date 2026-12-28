#pragma once
#include <stdint.h>
#include <stddef.h>

typedef struct SuiEvent {
    uint64_t window, key;
    uint32_t kind, modifiers;
    float x, y, width, height, scale, delta;
} SuiEvent;

enum SuiKind {
    PAINT_FRAME = 1, REQUEST_CLOSE, POINTER_DOWN, POINTER_UP, POINTER_MOVE, WHEEL,
    KEY_DOWN, KEY_UP, TEXT_INPUT, FOCUS_IN, FOCUS_OUT, MENU, DROP_PATH, ACTIVATE,
    COMPOSING, CANCEL_POINTER, POINTER_LEAVE, IDLE
};
