// AccessibilityTree ABI. Each name is followed by a NUL-terminated value.
#include <stdio.h>
#include <stdlib.h>

#define CHECK(expr) do { if (!(expr)) { \
    fprintf(stderr, "%s:%d failed %s\n", __FILE__, __LINE__, #expr); \
    exit(EXIT_FAILURE); \
} } while (0)

static const PickerEntry picker_rows[] = {
    {20,  5, 16, 0,   0, 200, 160},
    {21,  3,  1, 0,   0, 200,  40},
    {501, 6,  8, 0,  40, 200,  40},
    {502, 6,  0, 0,  80, 200,  40},
    {506, 6,  2, 0, 120, 200,  40},
};
static const char picker_text[] = "Components\0\0Find\0\0Switch\0\0Checkbox\0\0Table\0\0";

static uint64_t publish_picker(void) {
    CHECK(sui_start());
    uint64_t token = sui_open("Picker", 6, 240, 200);
    CHECK(token);
    CHECK(sui_accessibility_publish(token, picker_rows, 5, picker_text, sizeof picker_text - 1));
    return token;
}

static void collapse_picker(uint64_t token) {
    const PickerEntry button = {20, 1, 32, 0, 0, 200, 40};
    const char text[] = "Components\0\0";
    CHECK(sui_accessibility_publish(token, &button, 1, text, sizeof text - 1));
}
