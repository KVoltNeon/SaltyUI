#define SUI_MOBILE_BUILD
#include "commands.h"
#include <stddef.h>
#include <string.h>

_Static_assert(offsetof(SuiMobileFrame, ops) == 232, "Android frame layout");
_Static_assert(sizeof(SuiOp) == 164, "Android operation layout");
_Static_assert(sizeof(SuiMobileFrame) == 2856, "Android frame capacity");

extern uint32_t sui_web_step(uint32_t, uint32_t, uint32_t, uint32_t,
                             float, float, float, float, float);
extern int32_t blood_last_trap_code(void);

// Calls are synchronous on the UI thread. Never retain a borrowed BLOOD slice.
static SuiMobileFrame *frame;
static int failed;

static SuiOp *op(uint32_t kind, uint32_t rgba, float x, float y, float w, float h) {
    if (!frame || frame->count >= 16) { failed = 1; return NULL; }
    SuiOp *item = &frame->ops[frame->count++];
    *item = (SuiOp){.kind=kind, .rgba=rgba, .x=x, .y=y, .width=w, .height=h};
    return item;
}

uint32_t sui_render_backdrop(uint64_t token, uint32_t save) {
    (void)token; (void)save;
    return 0;
}

uint32_t sui_render_begin(uint64_t token, uint32_t background) {
    if (!frame || token != 1) return 0;
    frame->background = background;
    return 1;
}

uint32_t sui_render_end(uint64_t token) { return token == 1 && frame && !failed; }

void sui_render_box(uint64_t token, float x, float y, float w, float h,
                    uint32_t rgba, float radius, float stroke) {
    SuiOp *item = op(1, rgba, x, y, w, h);
    if (item) { item->size = radius; item->stroke = stroke; }
}

void sui_render_label(uint64_t token, float x, float y, float w, float h,
                      const char *bytes, size_t len, float size, uint32_t rgba, uint32_t weight) {
    SuiOp *item = op(2, rgba, x, y, w, h);
    if (!item || len >= sizeof(item->text)) { failed = 1; return; }
    item->size = size;
    /* The preview host only has the system face. Preserve its numeric weight. */
    uint32_t family = weight & 0xfffff000u;
    item->weight = (family == 0x53551000u || family == 0x53552000u) ? weight & 0xfffu : weight;
    if (len) memcpy(item->text, bytes, len);
}

void sui_render_line(uint64_t token, float x, float y, float x2, float y2,
                     uint32_t rgba, float stroke) {
    SuiOp *item = op(3, rgba, x, y, x2, y2);
    if (item) item->stroke = stroke;
}

void sui_render_clip(uint64_t token, float x, float y, float w, float h) {
    op(4, 0, x, y, w, h);
}
void sui_render_unclip(uint64_t token) { op(5, 0, 0, 0, 0, 0); }

// Single-line Lights has no selection. Fail the frame if an unsupported mark arrives.
void sui_render_mark(uint64_t token, float x, float y, float w, float h,
                     const char *bytes, size_t count, uint64_t first, uint64_t last,
                     float size, uint32_t color, uint32_t weight) {
    failed = 1;
}

// Scene.present references this entry for shaped editor carets. The mobile
// bridge has no native text shaper, so return 0 without writing metrics.
uint32_t sui_render_caret(float w, float h, const char *bytes, size_t len,
                          uint64_t byte, float size, uint32_t weight, void *out) {
    (void)w; (void)h; (void)bytes; (void)len;
    (void)byte; (void)size; (void)weight; (void)out;
    return 0;
}

// Scene.present references this entry even when Lights records no such commands.
// The fixed mobile packet cannot represent images, gradients or path segments.
void sui_render_premium(uint64_t token, uint32_t kind, float x, float y, float w, float h,
                        const char *bytes, size_t count, uint32_t a, uint32_t b,
                        float radius, float width) {
    failed = 1;
}

uint32_t sui_accessibility_publish(uint64_t token, const void *entries, size_t count,
                                   const char *bytes, size_t len) {
    if (!frame || count != 1 || len < 2 || !entries || !bytes) return 0;
    const char *split = memchr(bytes, 0, len);
    if (!split || split == bytes + len - 1 || bytes[len - 1] != 0) return 0;
    size_t label = (size_t)(split - bytes);
    size_t value = len - label - 2;
    if (label >= sizeof(frame->label) || value >= sizeof(frame->value)) return 0;
    memcpy((char *)frame + offsetof(SuiMobileFrame, key), entries, 32);
    memcpy(frame->label, bytes, label);
    memcpy(frame->value, split + 1, value);
    return 1;
}

// Android selects BLOOD's Linux publishers. The fixed Lights packet has
// no editor, range or custom action fields. Reject metadata before copying
// the node. Slice pointers are borrowed only for this synchronous call.
uint32_t sui_accessibility_publish_editor(uint64_t token, const void *entries, size_t count,
        const char *bytes, size_t len, uint64_t key, uint64_t anchor, uint64_t caret, uint64_t revision) {
    if (key || anchor || caret || revision) return 0;
    return sui_accessibility_publish(token,entries,count,bytes,len);
}

uint32_t sui_accessibility_publish_ranges(uint64_t token, const void *entries, size_t count,
        const char *bytes, size_t len, uint64_t key, uint64_t anchor, uint64_t caret, uint64_t revision,
        const void *ranges, size_t range_count) {
    (void)ranges;
    if (range_count) return 0;
    return sui_accessibility_publish_editor(token,entries,count,bytes,len,key,anchor,caret,revision);
}

uint32_t sui_accessibility_publish_actions(uint64_t token, const void *entries, size_t count,
        const char *bytes, size_t len, uint64_t key, uint64_t anchor, uint64_t caret, uint64_t revision,
        const void *ranges, size_t range_count, const uint64_t *keys, size_t action_count,
        const int32_t *ids, size_t id_count, const char *names, size_t name_bytes) {
    (void)keys; (void)ids; (void)names;
    if (action_count || id_count || name_bytes) return 0;
    return sui_accessibility_publish_ranges(token,entries,count,bytes,len,key,anchor,caret,revision,
        ranges,range_count);
}

uint32_t sui_mobile_frame(SuiMobileFrame *out, uint32_t state, uint32_t kind, uint32_t key,
                          float x, float y, float width, float height, float scale) {
    if (frame || !out) return UINT32_MAX;
    memset(out, 0, sizeof(*out));
    frame = out;
    failed = 0;
    uint32_t next = sui_web_step(state, kind, key, 0, x, y, width, height, scale);
    frame = NULL;
    return blood_last_trap_code() || failed || !out->key ? UINT32_MAX : next;
}

#if defined(__ANDROID__)
#include <jni.h>
static jint JNICALL android_step(
    JNIEnv *env, jclass cls, jobject buffer, jint state, jint kind, jint key,
    jfloat x, jfloat y, jfloat width, jfloat height, jfloat scale) {
    if ((*env)->GetDirectBufferCapacity(env, buffer) < (jlong)sizeof(SuiMobileFrame)) return -1;
    SuiMobileFrame *out = (*env)->GetDirectBufferAddress(env, buffer);
    return (jint)sui_mobile_frame(out, state, kind, key, x, y, width, height, scale);
}

// BLOOD's Android linker exports JNI_OnLoad but hides arbitrary C symbols.
JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM *vm, void *reserved) {
    JNIEnv *env = NULL;
    if ((*vm)->GetEnv(vm, (void **)&env, JNI_VERSION_1_6) != JNI_OK) return JNI_ERR;
    jclass type = (*env)->FindClass(env, "org/saltyui/lights/Lights");
    if (!type) return JNI_ERR;
    const JNINativeMethod methods[] = {
        {"step", "(Ljava/nio/ByteBuffer;IIIFFFFF)I", (void *)android_step}
    };
    jint status = (*env)->RegisterNatives(env, type, methods, 1);
    (*env)->DeleteLocalRef(env, type);
    return status == JNI_OK ? JNI_VERSION_1_6 : JNI_ERR;
}
#endif
