#pragma once
#include <stdint.h>

// This single-control adapter bounds its transfer storage and rejects excess data.
typedef struct {
    uint32_t kind, rgba;
    float x, y, width, height, size, stroke;
    uint32_t weight;
    char text[128];
} SuiOp;

typedef struct {
    uint32_t background, count;
    uint64_t key;
    uint32_t role, flags;
    float x, y, width, height;
    char label[96], value[96];
    SuiOp ops[16];
} SuiMobileFrame;

#if defined(_WIN32) && defined(SUI_MOBILE_BUILD)
__declspec(dllexport)
#endif
uint32_t sui_mobile_frame(SuiMobileFrame *out, uint32_t state, uint32_t kind, uint32_t key,
                          float x, float y, float width, float height, float scale);
