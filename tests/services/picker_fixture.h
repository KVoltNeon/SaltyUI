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

static void publish_dialogs(uint64_t token) {
    const PickerEntry entries[] = {
        {20, 28, 0, 0, 0, 200, 140}, {21, 29, 0, 10, 20, 180, 80},
    };
    const char text[] = "Tools\0\0Discard changes?\0\0";
    CHECK(sui_accessibility_publish(token, entries, 2, text, sizeof text - 1));
}

static void publish_switch(uint64_t token, uint32_t state) {
    const PickerEntry item = {20, 30, state, 0, 0, 120, 28};
    const char text[] = "Offline\0\0";
    CHECK(sui_accessibility_publish(token, &item, 1, text, sizeof text - 1));
}

static void publish_tabs(uint64_t token) {
    const PickerEntry rows[] = {
        {300, 32, 0, 0, 0, 200, 28}, {301, 31, 8, 0, 0, 80, 28},
        {302, 31, 2, 86, 0, 80, 28}, {303, 33, 0, 0, 34, 200, 90},
        {304, 37, 0, 0, 124, 200, 48},
    };
    const char text[] = "Tabs\0\0Overview\0\0Files\0\0Overview panel\0\0Document actions\0\0";
    CHECK(sui_accessibility_publish(token, rows, 5, text, sizeof text - 1));
}

static void publish_notifications(uint64_t token, int changed) {
    const PickerEntry rows[] = {
        {400, 36, 0, 0, 0, 200, 80}, {401, 34, 0, 0, 0, 200, 40}, {402, 35, 0, 0, 40, 200, 40}
    };
    const char text[] = "Notifications\0\0Saved\0Version 1\0Offline\0\0";
    const char update[] = "Notifications\0\0Saved\0Version 2\0Offline\0\0";
    CHECK(sui_accessibility_publish(token, rows, 3, changed ? update : text, sizeof text - 1));
}

static void publish_checkbox(uint64_t token, uint32_t state) {
    const PickerEntry box = {30, 4, state, 0, 0, 200, 40};
    const char text[] = "Select all\0\0";
    CHECK(sui_accessibility_publish(token, &box, 1, text, sizeof text - 1));
}

// Numeric IDs intentionally check the BLOOD wire format, independently of SuiRole.
static void publish_choices(uint64_t token) {
    const PickerEntry rows[] = {
        {100, 10, 0,   0, 0, 200, 40}, {502, 11, 4,   0,  0, 200, 20},
        {102, 11, 2,   0,20, 200, 20}, {103, 12,16,   0, 40, 200, 60},
        {104, 13, 0,   0,40, 200, 20}, {105, 14, 4,   0, 60, 200, 20},
        {106, 17, 4,   0,80, 200, 20}, {107, 15,32,   0,100, 200, 20},
        {108, 16, 0,   0,120,200, 20}, {109,  3,384,  0,140, 200, 40},
        {110,  5,528,  0,180,200, 20},
    };
    const char text[] = "Theme\0\0Light\0Daytime\0Auto\0\0View\0\0Zoom\0\0Wrap\0\0Full\0\0"
        "Tags\0\0Main\0\0Notes\0A\nB\0Items\0\0";
    CHECK(sui_accessibility_publish(token, rows, sizeof rows / sizeof *rows, text, sizeof text - 1));
}

static void publish_data_controls(uint64_t token) {
    const PickerEntry rows[] = {
        {201, 18,512,  0,  0, 200, 40}, {202, 19,  8,  0, 20, 200, 20},
        {203, 20,  0,  0,  0, 200, 20}, {204, 21,  0,  0, 40, 200, 40},
        {205, 22, 16,  0, 40, 200, 20}, {206, 22, 34,  0, 60, 200, 20},
        {207, 23,  0,  0, 80, 200, 40}, {208, 24,  8,  0, 80,  26, 20},
        {209, 25,  1,  0,120,  40, 20}, {210, 26,  0,  0,120, 200, 20},
        {211, 27,  0,  0, 20, 100, 20}, {212, 20,256,  0, 80, 100, 20},
        {213, 25,256, 40,120,  40, 20},
    };
    const char text[] = "Rows\0\0Atlas\0\0Name\0Ascending\0Folders\0\0Files\0\0Other\0\0"
        "May\0\0May 1\0\0Hour\0" "13\0Time\0\0Name\0Atlas\0Mon\0\0Minute\0" "58\0";
    CHECK(sui_accessibility_publish(token, rows, sizeof rows / sizeof *rows, text, sizeof text - 1));
}
