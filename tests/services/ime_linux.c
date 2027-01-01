// Exercise the production GTK callbacks and event transport without a live IME.
#include "../../native/desktop_linux.c"
#include <assert.h>

typedef struct {
    GtkIMContext parent;
    const char *text;
    gint cursor;
    GdkRectangle location;
} ProbeContext;
typedef GtkIMContextClass ProbeContextClass;
G_DEFINE_TYPE(ProbeContext, probe_context, GTK_TYPE_IM_CONTEXT)

static void probe_get(GtkIMContext *im, char **text, PangoAttrList **attrs, gint *cursor) {
    ProbeContext *p = (ProbeContext *)im;
    if (text) *text = g_strdup(p->text);
    if (attrs) *attrs = pango_attr_list_new();
    if (cursor) *cursor = p->cursor;
}
static void probe_location(GtkIMContext *im, GdkRectangle *rect) {
    ((ProbeContext *)im)->location = *rect;
}
static void probe_context_init(ProbeContext *p) { p->text = ""; }
static void probe_context_class_init(ProbeContextClass *c) {
    c->get_preedit_string = probe_get;
    c->set_cursor_location = probe_location;
}
static void expect_delta(Window *w, unsigned kind, uint64_t key, const char *text, float delta) {
    SuiEvent packet;
    char value[64] = {0};
    assert(strlen(text) < sizeof value);
    assert(sui_next(&packet,0) == strlen(text)+1);
    assert(packet.kind == kind && packet.window == w->id && packet.key == key);
    assert(packet.scale == w->scale && packet.delta == delta);
    sui_take(value,sizeof value);
    assert(!strcmp(value,text) && g_queue_is_empty(&queue));
}
static void expect(Window *w, unsigned kind, uint64_t key, const char *text) {
    expect_delta(w,kind,key,text,0);
}
static void check_chord(Window *w, guint symbol, guint state, uint64_t key, unsigned mask, gboolean down) {
    GdkEvent e = {.key = {.type = down ? GDK_KEY_PRESS : GDK_KEY_RELEASE, .state = state, .keyval = symbol}};
    input(NULL,&e,w);
    Message *m = g_queue_peek_head(&queue);
    assert(m && m->packet.modifiers == mask && e.key.state == state);
    expect(w,down ? KEY_DOWN : KEY_UP,key,"");
}
static void check_host_input(Window *w) {
    check_chord(w,GDK_KEY_Control_L,0,17,2,TRUE);
    check_chord(w,GDK_KEY_Shift_R,GDK_CONTROL_MASK,16,3,TRUE);
    check_chord(w,GDK_KEY_KP_Left,GDK_CONTROL_MASK|GDK_SHIFT_MASK,37,3,TRUE);
    check_chord(w,GDK_KEY_Shift_R,GDK_CONTROL_MASK|GDK_SHIFT_MASK,16,2,FALSE);
    check_chord(w,GDK_KEY_Control_L,GDK_CONTROL_MASK,17,0,FALSE);
    check_chord(w,GDK_KEY_Super_L,0,91,16,TRUE);
    check_chord(w,GDK_KEY_Print,GDK_MOD4_MASK,44,16,TRUE);
    check_chord(w,GDK_KEY_Super_L,GDK_SUPER_MASK|GDK_MOD4_MASK,91,0,FALSE);
    check_chord(w,GDK_KEY_KP_Delete,0,46,0,TRUE);
    check_chord(w,GDK_KEY_KP_Home,0,36,0,TRUE);
    check_chord(w,GDK_KEY_KP_Page_Down,0,34,0,TRUE);
    GdkEvent menu = {.key = {.type = GDK_KEY_PRESS, .keyval = GDK_KEY_Menu, .hardware_keycode = 135}};
    input(NULL,&menu,w);
    expect(w,KEY_DOWN,93,"");
    menu.type = GDK_KEY_RELEASE;
    input(NULL,&menu,w);
    expect(w,KEY_UP,93,"");
    GdkEvent wheel = {.scroll = {.type = GDK_SCROLL, .direction = GDK_SCROLL_SMOOTH, .delta_y = 1}};
    input(NULL,&wheel,w);
    expect_delta(w,WHEEL,1,"",-1);
    wheel.scroll.delta_y = -0.25;
    input(NULL,&wheel,w);
    expect_delta(w,WHEEL,1,"",0.25);
    wheel.scroll.direction = GDK_SCROLL_DOWN;
    input(NULL,&wheel,w);
    expect_delta(w,WHEEL,0,"",-1);
}
static void check_pointer_leave(Window *w) {
    GdkEvent *button = gdk_event_new(GDK_BUTTON_PRESS);
    button->button.button = 1;
    GdkEvent leave = {.crossing = {.type = GDK_LEAVE_NOTIFY, .mode = GDK_CROSSING_NORMAL}};
    input(NULL,button,w);
    expect(w,POINTER_DOWN,1,"");
    assert(!w->trigger);
    input(NULL,&leave,w);
    expect(w,POINTER_LEAVE,0,"");
    w->wayland_buttons = g_hash_table_new(g_direct_hash,g_direct_equal);
    input(NULL,button,w);
    expect(w,POINTER_DOWN,1,"");
    GdkEvent keyboard = {.grab_broken = {.type = GDK_GRAB_BROKEN, .keyboard = TRUE}};
    assert(!input(NULL,&keyboard,w) && g_queue_is_empty(&queue));
    leave.crossing.mode = GDK_CROSSING_GRAB;
    input(NULL,&leave,w);
    expect(w,POINTER_LEAVE,0,"");
    leave.crossing.mode = GDK_CROSSING_NORMAL;
    input(NULL,&leave,w);
    Message *cancel = g_queue_pop_head(&queue);
    assert(cancel && cancel->packet.kind == CANCEL_POINTER && cancel->packet.window == w->id);
    g_free(cancel);
    expect(w,POINTER_LEAVE,0,"");
    input(NULL,&leave,w);
    expect(w,POINTER_LEAVE,0,"");
    g_clear_pointer(&w->wayland_buttons,g_hash_table_unref);
    assert(!w->trigger);
    gdk_event_free(button);
}
static void check_key_repeat(Window *w) {
    GdkEvent esc = {.key = {.type = GDK_KEY_PRESS, .keyval = GDK_KEY_Escape, .hardware_keycode = 9}};
    GdkEvent key = {.key = {.type = GDK_KEY_PRESS, .keyval = GDK_KEY_a, .hardware_keycode = 38}};
    GdkEvent blur = {.focus_change = {.type = GDK_FOCUS_CHANGE, .in = FALSE}};
    input(NULL,&esc,w);
    expect(w,KEY_DOWN,27,"");
    input(NULL,&key,w);
    expect(w,KEY_DOWN,'A',"");
    input(NULL,&esc,w);
    expect_delta(w,KEY_DOWN,27,"",1);
    input(NULL,&key,w);
    expect_delta(w,KEY_DOWN,'A',"",1);
    esc.type = GDK_KEY_RELEASE;
    input(NULL,&esc,w);
    expect(w,KEY_UP,27,"");
    esc.type = GDK_KEY_PRESS;
    input(NULL,&esc,w);
    expect(w,KEY_DOWN,27,"");
    input(NULL,&blur,w);
    expect(w,FOCUS_OUT,0,"");
    input(NULL,&esc,w);
    expect(w,KEY_DOWN,27,"");
    input(NULL,&blur,w);
    expect(w,FOCUS_OUT,0,"");
}
int main(void) {
    windows = g_hash_table_new(g_direct_hash,g_direct_equal);
    ProbeContext *p = g_object_new(probe_context_get_type(),NULL);
    Window w = {.id = 1, .im = GTK_IM_CONTEXT(p)};
    g_hash_table_insert(windows,GSIZE_TO_POINTER(1),&w);
    g_signal_connect(w.im,"preedit-changed",G_CALLBACK(preedit),&w);
    g_signal_connect(w.im,"commit",G_CALLBACK(commit),&w);
    for (w.scale = 1; w.scale <= 2; ++w.scale) {
        p->text = "α🦊仮e\xcc\x81";
        const uint64_t keys[] = {1,3,7,10,11,13,0};
        for (guint i = 0; i < G_N_ELEMENTS(keys); ++i) {
            p->cursor = i;
            g_signal_emit_by_name(w.im,"preedit-changed");
            assert(w.composing);
            expect(&w,COMPOSING,keys[i],p->text);
        }
        sui_ime(w.id,41.25f,79.25f);
        assert(p->location.x == 41 && p->location.y == 79 && p->location.width == 1 && p->location.height == 1);
        p->text = "";
        p->cursor = 0;
        g_signal_emit_by_name(w.im,"preedit-changed");
        assert(!w.composing);
        expect(&w,COMPOSING,0,"");
        g_signal_emit_by_name(w.im,"commit","仮名");
        expect(&w,TEXT_INPUT,0,"仮名");
        // Some input methods commit without a final empty preedit.
        p->text = "ka";
        g_signal_emit_by_name(w.im,"preedit-changed");
        expect(&w,COMPOSING,1,"ka");
        g_signal_emit_by_name(w.im,"commit","か");
        expect(&w,TEXT_INPUT,0,"か");
        assert(!w.composing);
        g_signal_emit_by_name(w.im,"preedit-changed");
        expect(&w,COMPOSING,1,"ka");
        GdkEvent blur = {.focus_change = {.type = GDK_FOCUS_CHANGE, .in = FALSE}};
        input(NULL,&blur,&w);
        expect(&w,FOCUS_OUT,0,"");
        assert(!w.composing);
        check_host_input(&w);
        check_pointer_leave(&w);
        check_key_repeat(&w);
    }
    g_object_unref(p);
    g_clear_pointer(&windows,g_hash_table_unref);
    puts("PASS GTK preedit cursor, commit, focus loss, candidate position, repeat, Menu and wheel packets at 1x and 2x");
}
