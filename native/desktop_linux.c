// GTK 3 platform bindings, for one GLib main context on the UI thread.
// BLOOD owns state, input routing, composition, layout and the display list.
#include "window.h"
#include <gtk/gtk.h>
#include <gtk/gtk-a11y.h>
#include <pango/pangocairo.h>
#include <limits.h>
#include <string.h>

uint32_t sui_render_install_font(const char *path, size_t n, float tracking, float at, float em) {
    (void)path; (void)n; (void)tracking; (void)at; (void)em;
    return 0;
}

typedef struct {
    uint64_t id;
    GtkWidget *win, *area;
    GHashTable *pictures;
    GtkIMContext *im;
    gboolean composing;
    cairo_surface_t *surface;
    cairo_t *cr;
    int width, height, scale;
    GdkEvent *trigger;
} Window;
typedef struct { SuiEvent packet; uint32_t length; char bytes[]; } Message;
typedef struct { uint64_t key; uint32_t role, state; float x, y, width, height; } Semantic;
uint32_t sui_accessibility_publish(uint64_t id, const Semantic *items, size_t count, const char *strings, size_t n);
static GQueue queue = G_QUEUE_INIT;
static GHashTable *windows;
static uint64_t next_id;

static Window *lookup(uint64_t id) {
    return windows ? g_hash_table_lookup(windows, GSIZE_TO_POINTER((gsize)id)) : NULL;
}

static void emit(Window *w, unsigned kind, uint64_t key, double x, double y, double delta,
                 GdkModifierType state, const char *text) {
    if (!w || !lookup(w->id)) return;
    size_t n = text ? strlen(text) : 0;
    if (n >= UINT32_MAX) return;
    unsigned mods = (state & GDK_SHIFT_MASK ? 1 : 0) | (state & GDK_CONTROL_MASK ? 2 : 0) |
                    (state & GDK_MOD1_MASK ? 4 : 0);
    SuiEvent packet = {w->id, key, kind, mods, x, y, w->width, w->height, w->scale, delta};
    Message *m = g_queue_peek_tail(&queue);
    if ((kind == PAINT_FRAME || kind == POINTER_MOVE) && m &&
        m->packet.kind == kind && m->packet.window == w->id) {
        m->packet = packet;
        return;
    }
    m = g_malloc(sizeof(*m) + n);
    m->packet = packet;
    m->length = (uint32_t)n;
    if (n) memcpy(m->bytes, text, n);
    g_queue_push_tail(&queue, m);
}

static void signal_only(Window *w, unsigned kind) { emit(w, kind, 0, 0, 0, 0, 0, NULL); }
static void release_surface(Window *w) {
    if (w->cr) { cairo_destroy(w->cr); w->cr = NULL; }
    if (w->surface) { cairo_surface_destroy(w->surface); w->surface = NULL; }
}
static void allocated(GtkWidget *area, GtkAllocation *a, Window *w) {
    int scale = gtk_widget_get_scale_factor(area);
    if (w->width != a->width || w->height != a->height || w->scale != scale) {
        w->width = a->width;
        w->height = a->height;
        w->scale = scale;
        release_surface(w);
        signal_only(w, PAINT_FRAME);
    }
}
static void rescaled(GtkWidget *area, GParamSpec *spec, Window *w) {
    GtkAllocation a;
    gtk_widget_get_allocation(area, &a);
    allocated(area, &a, w);
}

static gboolean draw(GtkWidget *area, cairo_t *cr, Window *w) {
    if (w->surface) {
        cairo_set_source_surface(cr, w->surface, 0, 0);
        cairo_paint(cr);
    } else signal_only(w, PAINT_FRAME);
    return TRUE;
}

static gboolean request_close(GtkWidget *win, GdkEvent *event, Window *w) {
    signal_only(w, REQUEST_CLOSE);
    return TRUE;
}

static uint64_t key_code(guint code) {
    switch (code) {
    case GDK_KEY_BackSpace: return 8;
    case GDK_KEY_ISO_Left_Tab: case GDK_KEY_Tab: return 9;
    case GDK_KEY_KP_Enter: case GDK_KEY_Return: return 13;
    case GDK_KEY_Escape: return 27;
    case GDK_KEY_space: case GDK_KEY_KP_Space: return 32;
    case GDK_KEY_Page_Up: return 33;
    case GDK_KEY_Page_Down: return 34;
    case GDK_KEY_End: return 35;
    case GDK_KEY_Home: return 36;
    case GDK_KEY_Left: return 37;
    case GDK_KEY_Up: return 38;
    case GDK_KEY_Right: return 39;
    case GDK_KEY_Down: return 40;
    case GDK_KEY_Insert: return 45;
    case GDK_KEY_Delete: return 46;
    // Keep printable punctuation separate from navigation and editing commands.
    case ';': case ':': return 186;
    case '=': case '+': return 187;
    case ',': case '<': return 188;
    case '-': case '_': return 189;
    case '.': case '>': return 190;
    case '/': case '?': return 191;
    case '`': case '~': return 192;
    case '[': case '{': return 219;
    case '\\': case '|': return 220;
    case ']': case '}': return 221;
    case '\'': case '"': return 222;
    default:
        if (code >= GDK_KEY_F1 && code <= GDK_KEY_F24) return 112 + code - GDK_KEY_F1;
        code = gdk_keyval_to_upper(code);
        return (code >= 'A' && code <= 'Z') || (code >= '0' && code <= '9') ? code : 0;
    }
}

static gboolean input(GtkWidget *widget, GdkEvent *event, Window *w) {
    GdkModifierType mods = 0;
    double x = 0, y = 0;
    gdk_event_get_coords(event, &x, &y);
    gdk_event_get_state(event, &mods);
    switch (event->type) {
    case GDK_KEY_PRESS: case GDK_KEY_RELEASE: {
        GdkEventKey *e = &event->key;
        uint64_t key = key_code(e->keyval);
        unsigned kind = event->type == GDK_KEY_PRESS ? KEY_DOWN : KEY_UP;
        // GTK's simple input context consumes printable keys, including Space.
        // Preserve button activation without sending candidate keys to the app.
        gboolean printable = !w->composing && (key == 32 || (key >= 48 && key <= 90) || key >= 186);
        if (printable) emit(w, kind, key, 0, 0, 0, mods, NULL);
        if (gtk_im_context_filter_keypress(w->im, e)) return TRUE;
        if (!printable) emit(w, kind, key, 0, 0, 0, mods, NULL);
        break;
    }
    case GDK_FOCUS_CHANGE:
        if (event->focus_change.in) { gtk_im_context_focus_in(w->im); signal_only(w, FOCUS_IN); }
        else { gtk_im_context_focus_out(w->im); signal_only(w, FOCUS_OUT); }
        return FALSE;
    case GDK_BUTTON_PRESS: case GDK_BUTTON_RELEASE: {
        if (w->trigger) gdk_event_free(w->trigger);
        w->trigger = gdk_event_copy(event);
        guint b = event->button.button;
        emit(w, event->type == GDK_BUTTON_PRESS ? POINTER_DOWN : POINTER_UP,
             b == 3 ? 2 : b == 2 ? 3 : b, x, y, 0, mods, NULL);
        break;
    }
    case GDK_MOTION_NOTIFY: emit(w, POINTER_MOVE, 0, x, y, 0, mods, NULL); break;
    case GDK_LEAVE_NOTIFY: signal_only(w, POINTER_LEAVE); break;
    case GDK_GRAB_BROKEN: signal_only(w, CANCEL_POINTER); break;
    case GDK_SCROLL: {
        GdkEventScroll *e = &event->scroll;
        double dy = e->direction == GDK_SCROLL_SMOOTH ? -e->delta_y :
                    e->direction == GDK_SCROLL_UP ? 1 : e->direction == GDK_SCROLL_DOWN ? -1 : 0;
        if (dy) emit(w, WHEEL, 0, x, y, dy, mods, NULL);
        break;
    }
    default: return FALSE;
    }
    return TRUE;
}

static void preedit(GtkIMContext *im, Window *w) {
    char *text = NULL;
    gtk_im_context_get_preedit_string(im, &text, NULL, NULL);
    w->composing = text && *text;
    emit(w, COMPOSING, 0, 0, 0, 0, 0, text);
    g_free(text);
}
static void commit(GtkIMContext *im, const char *text, Window *w) {
    if (text && *text && (unsigned char)text[0] >= 32 && *text != 127)
        emit(w, TEXT_INPUT, 0, 0, 0, 0, 0, text);
}
static void dropped(GtkWidget *area, GdkDragContext *drag, int x, int y, GtkSelectionData *data,
                    unsigned info, unsigned time, Window *w) {
    char **uris = gtk_selection_data_get_uris(data);
    gboolean accepted = FALSE;
    for (int i = 0; uris && uris[i]; ++i) {
        char *path = g_filename_from_uri(uris[i], NULL, NULL);
        if (!path) continue;
        char *utf8 = g_filename_to_utf8(path, -1, NULL, NULL, NULL);
        if (utf8) {
            emit(w, DROP_PATH, 0, x, y, 0, 0, utf8);
            accepted = TRUE;
        }
        g_free(utf8);
        g_free(path);
    }
    g_strfreev(uris);
    gtk_drag_finish(drag, accepted, FALSE, time);
}

static GtkWidget *new_area(void);
int32_t sui_start(void) {
    if (windows || !gtk_init_check(NULL, NULL)) return 0;
    windows = g_hash_table_new(g_direct_hash, g_direct_equal);
    return 1;
}

uint64_t sui_open(const char *title, size_t len, int width, int height) {
    if (!windows || width <= 0 || height <= 0 || len > INT_MAX) return 0;
    Window *w = g_new0(Window, 1);
    w->id = ++next_id;
    g_hash_table_insert(windows, GSIZE_TO_POINTER((gsize)w->id), w);
    w->win = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    w->area = new_area();
    w->im = gtk_im_multicontext_new();
    char *caption = len ? g_strndup(title, len) : g_strdup("");
    gtk_window_set_title(GTK_WINDOW(w->win), caption);
    g_free(caption);
    gtk_window_set_default_size(GTK_WINDOW(w->win), width, height);
    gtk_container_add(GTK_CONTAINER(w->win), w->area);
    gtk_widget_set_can_focus(w->area, TRUE);
    gtk_widget_add_events(w->area, GDK_KEY_PRESS_MASK | GDK_KEY_RELEASE_MASK | GDK_FOCUS_CHANGE_MASK |
        GDK_BUTTON_PRESS_MASK | GDK_BUTTON_RELEASE_MASK | GDK_LEAVE_NOTIFY_MASK |
        GDK_POINTER_MOTION_MASK | GDK_SCROLL_MASK | GDK_SMOOTH_SCROLL_MASK);
    gtk_drag_dest_set(w->area, GTK_DEST_DEFAULT_ALL, NULL, 0, GDK_ACTION_COPY);
    gtk_drag_dest_add_uri_targets(w->area);
    g_signal_connect(w->win, "delete-event", G_CALLBACK(request_close), w);
    g_signal_connect(w->area, "size-allocate", G_CALLBACK(allocated), w);
    g_signal_connect(w->area, "notify::scale-factor", G_CALLBACK(rescaled), w);
    g_signal_connect(w->area, "draw", G_CALLBACK(draw), w);
    g_signal_connect(w->area, "event", G_CALLBACK(input), w);
    g_signal_connect(w->area, "drag-data-received", G_CALLBACK(dropped), w);
    g_signal_connect(w->im, "commit", G_CALLBACK(commit), w);
    g_signal_connect(w->im, "preedit-changed", G_CALLBACK(preedit), w);
    gtk_widget_show_all(w->win);
    gtk_im_context_set_client_window(w->im, gtk_widget_get_window(w->area));
    gtk_widget_grab_focus(w->area);
    return w->id;
}
uint64_t sui_open_config(const char *title, size_t len, int32_t width, int32_t height, uint32_t flags) {
    return sui_open(title, len, width, height);
}
uint32_t sui_caption(uint64_t id, float height, float left, float right) { return 0; }
void sui_window_minimum(uint64_t id, int32_t width, int32_t height) {
    Window *w = lookup(id);
    if (w) gtk_widget_set_size_request(w->area, width ? width : -1, height ? height : -1);
}
uint32_t sui_reduced_motion(void) {
    gboolean enabled = TRUE;
    GtkSettings *settings = gtk_settings_get_default();
    if (settings) g_object_get(settings, "gtk-enable-animations", &enabled, NULL);
    return !enabled;
}
uint32_t sui_refresh_hz(uint64_t id) {
    Window *w = lookup(id);
    GdkWindow *window = w ? gtk_widget_get_window(w->area) : NULL;
    if (!window) return 0;
    GdkMonitor *monitor = gdk_display_get_monitor_at_window(gdk_window_get_display(window), window);
    return monitor ? (gdk_monitor_get_refresh_rate(monitor) + 500) / 1000 : 0;
}
void sui_window_action(uint64_t id, uint32_t action) {
    Window *w = lookup(id);
    if (!w) return;
    GtkWindow *win = GTK_WINDOW(w->win);
    if (action == 1) gtk_window_iconify(win);
    else if (gtk_window_is_maximized(win)) gtk_window_unmaximize(win);
    else gtk_window_maximize(win);
}
void sui_close(uint64_t id) {
    Window *w = lookup(id);
    if (!w) return;
    sui_accessibility_publish(id, NULL, 0, NULL, 0);
    g_hash_table_remove(windows, GSIZE_TO_POINTER((gsize)id));
    gtk_im_context_set_client_window(w->im, NULL);
    gtk_widget_destroy(w->win);
    g_object_unref(w->im);
    if (w->trigger) gdk_event_free(w->trigger);
    release_surface(w);
    if (w->pictures) g_hash_table_unref(w->pictures);
    for (GList *it = queue.head, *next; it; it = next) {
        next = it->next;
        Message *m = it->data;
        if (m->packet.window == id) { g_queue_delete_link(&queue, it); g_free(m); }
    }
    g_free(w);
}
void sui_stop(void) {
    if (!windows) return;
    while (g_hash_table_size(windows)) {
        GHashTableIter iter;
        gpointer key;
        g_hash_table_iter_init(&iter, windows);
        if (g_hash_table_iter_next(&iter, &key, NULL)) sui_close((uint64_t)GPOINTER_TO_SIZE(key));
    }
    g_clear_pointer(&windows, g_hash_table_unref);
    g_queue_clear_full(&queue, g_free);
}
void sui_redraw(uint64_t id) { signal_only(lookup(id), PAINT_FRAME); }
void sui_ime(uint64_t id, float x, float y) {
    Window *w = lookup(id);
    GdkRectangle pos = {(int)x, (int)y, 1, 1};
    if (w) gtk_im_context_set_cursor_location(w->im, &pos);
}
static gboolean timed_out(gpointer data) { *(gboolean *)data = TRUE; return G_SOURCE_REMOVE; }
uint32_t sui_next(SuiEvent *packet, uint32_t wait) {
    if (!windows || !packet) return 0;
    // A stream of immediate redraw requests must not starve GTK input or
    // compositor work. Service one ready source even with packets queued.
    if (!g_queue_is_empty(&queue)) g_main_context_iteration(NULL, FALSE);
    gboolean timeout = FALSE;
    guint timer = wait && wait != UINT32_MAX ? g_timeout_add(wait, timed_out, &timeout) : 0;
    while (g_queue_is_empty(&queue) && !timeout) {
        if (!g_main_context_iteration(NULL, wait != 0) && !wait) break;
    }
    if (timer && !timeout) g_source_remove(timer);
    Message *m = g_queue_peek_head(&queue);
    if (!m) { *packet = (SuiEvent){.kind = IDLE}; return 1; }
    *packet = m->packet;
    return m->length + 1;
}
uint32_t sui_next_ns(SuiEvent *packet, uint32_t ns) {
    return sui_next(packet, ns / 1000000 + (ns % 1000000 != 0));
}
void sui_take(char *payload, size_t n) {
    Message *m = g_queue_pop_head(&queue);
    if (m && m->length && n >= m->length) memcpy(payload, m->bytes, m->length);
    g_free(m);
}

static cairo_t *context(uint64_t id) {
    Window *w = lookup(id);
    return w ? w->cr : NULL;
}
static void color(cairo_t *cr, uint32_t c) {
    cairo_set_source_rgba(cr, (c >> 24) / 255., ((c >> 16) & 255) / 255.,
                          ((c >> 8) & 255) / 255., (c & 255) / 255.);
}
uint32_t sui_render_backdrop(uint64_t id, uint32_t save) {
    (void)id; (void)save;
    return 0;
}

uint32_t sui_render_begin(uint64_t id, uint32_t bg) {
    Window *w = lookup(id);
    if (!w || w->cr || w->width <= 0 || w->height <= 0 || w->scale <= 0 ||
        w->width > INT_MAX / w->scale || w->height > INT_MAX / w->scale) return 0;
    if (!w->surface) {
        w->surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, w->width * w->scale, w->height * w->scale);
        if (cairo_surface_status(w->surface) != CAIRO_STATUS_SUCCESS) { release_surface(w); return 0; }
        cairo_surface_set_device_scale(w->surface, w->scale, w->scale);
    }
    w->cr = cairo_create(w->surface);
    cairo_set_operator(w->cr, CAIRO_OPERATOR_SOURCE);
    color(w->cr, bg);
    cairo_paint(w->cr);
    cairo_set_operator(w->cr, CAIRO_OPERATOR_OVER);
    return 1;
}
uint32_t sui_render_end(uint64_t id) {
    Window *w = lookup(id);
    if (!w || !w->cr) return 0;
    gboolean ok = cairo_status(w->cr) == CAIRO_STATUS_SUCCESS;
    cairo_destroy(w->cr);
    w->cr = NULL;
    if (ok) gtk_widget_queue_draw(w->area);
    return ok;
}
void sui_render_clip(uint64_t id, float x, float y, float w, float h) {
    cairo_t *cr = context(id);
    if (!cr) return;
    cairo_save(cr);
    cairo_rectangle(cr, x, y, MAX(0,w), MAX(0,h));
    cairo_clip(cr);
}
void sui_render_unclip(uint64_t id) {
    cairo_t *cr = context(id);
    if (cr) cairo_restore(cr);
}
static void round_box(cairo_t *cr, float x, float y, float w, float h, float r) {
    if (r > 0) {
        cairo_new_sub_path(cr);
        cairo_arc(cr, x+w-r, y+r, r, -G_PI_2, 0);
        cairo_arc(cr, x+w-r, y+h-r, r, 0, G_PI_2);
        cairo_arc(cr, x+r, y+h-r, r, G_PI_2, G_PI);
        cairo_arc(cr, x+r, y+r, r, G_PI, G_PI + G_PI_2);
        cairo_close_path(cr);
    } else cairo_rectangle(cr, x, y, w, h);
}
static PangoLayout *layout(cairo_t *cr, const char *s, size_t n, float size, unsigned weight);
#include "premium_linux.inc"
void sui_render_box(uint64_t id, float x, float y, float w, float h, uint32_t c, float r, float stroke) {
    cairo_t *cr = context(id);
    if (!cr) return;
    color(cr, c);
    round_box(cr, x, y, w, h, r);
    if (stroke > 0) { cairo_set_line_width(cr, stroke); cairo_stroke(cr); }
    else cairo_fill(cr);
}
void sui_render_line(uint64_t id, float x, float y, float x2, float y2, uint32_t c, float stroke) {
    cairo_t *cr = context(id);
    if (!cr) return;
    color(cr, c);
    cairo_set_line_width(cr, stroke);
    cairo_move_to(cr, x, y);
    cairo_line_to(cr, x2, y2);
    cairo_stroke(cr);
}

static PangoLayout *layout(cairo_t *cr, const char *s, size_t n, float size, unsigned weight) {
    if (n > INT_MAX || !(size > 0) || size > 100000) return NULL;
    PangoLayout *l;
    if (cr) l = pango_cairo_create_layout(cr);
    else {
        PangoContext *ctx = pango_font_map_create_context(pango_cairo_font_map_get_default());
        l = pango_layout_new(ctx);
        g_object_unref(ctx);
    }
    PangoFontDescription *font = pango_font_description_new();
    const unsigned family = weight & 0xfffff000u;
    pango_font_description_set_family(font, family == 0x53551000u ? "serif" :
        family == 0x53552000u ? "monospace" : "sans-serif");
    if (family == 0x53551000u || family == 0x53552000u) weight &= 0xfffu;
    pango_font_description_set_weight(font, weight > 0 && weight <= 999 ? (PangoWeight)weight : PANGO_WEIGHT_NORMAL);
    pango_font_description_set_absolute_size(font, size * PANGO_SCALE);
    pango_layout_set_font_description(l, font);
    pango_font_description_free(font);
    pango_layout_set_text(l, n ? s : "", (int)n);
    return l;
}

typedef struct { float width, height, baseline; } Metrics;
uint32_t sui_render_metrics(const char *s, size_t n, float size, unsigned weight, Metrics *out) {
    PangoLayout *l = layout(NULL, s, n, size, weight);
    if (!l) return 0;
    gboolean ok = out && pango_layout_get_line_count(l) == 1;
    if (ok) {
        int w, h;
        pango_layout_get_size(l, &w, &h);
        *out = (Metrics){w / (float)PANGO_SCALE, h / (float)PANGO_SCALE, pango_layout_get_baseline(l) / (float)PANGO_SCALE};
    }
    g_object_unref(l);
    return ok;
}
uint64_t sui_render_hit(const char *s, size_t n, float size, unsigned weight, float x) {
    PangoLayout *l = layout(NULL, s, n, size, weight);
    if (!l) return UINT64_MAX;
    uint64_t result = UINT64_MAX;
    if (pango_layout_get_line_count(l) == 1 && x == x) {
        int index = 0, trailing = 0;
        pango_layout_xy_to_index(l, (int)CLAMP((double)x * PANGO_SCALE, INT_MIN, INT_MAX), 0, &index, &trailing);
        const char *start = pango_layout_get_text(l);
        result = g_utf8_offset_to_pointer(start + index, trailing) - start;
    }
    g_object_unref(l);
    return result;
}
uint32_t sui_render_caret(float w, float h, const char *s, size_t n, uint64_t byte,
                          float size, uint32_t weight, SuiCaret *out) {
    if (!out || (!s && n) || !(w > 0) || !(h > 0) || byte > n || n > INT_MAX ||
        (byte < n && ((unsigned char)s[byte] & 192) == 128)) return 0;
    PangoLayout *l = layout(NULL, s, n, size, weight);
    if (!l) return 0;
    gboolean ok = pango_layout_get_line_count(l) == 1 && byte <= strlen(pango_layout_get_text(l));
    if (ok) {
        int height;
        PangoRectangle r;
        pango_layout_get_size(l, NULL, &height);
        pango_layout_get_cursor_pos(l, (int)byte, &r, NULL);
        out->x = r.x / (float)PANGO_SCALE;
        out->y = (h - height / (float)PANGO_SCALE) * 0.5f + r.y / (float)PANGO_SCALE;
        out->height = r.height / (float)PANGO_SCALE;
    }
    g_object_unref(l);
    return ok;
}
static void paint_text(uint64_t id, float x, float y, float w, float h, const char *s, size_t n,
                       uint64_t a, uint64_t b, float size, uint32_t c, unsigned weight) {
    cairo_t *cr = context(id);
    if (!cr) return;
    PangoLayout *l = layout(cr, s, n, size, weight);
    if (!l) return;
    int height;
    pango_layout_get_size(l, NULL, &height);
    double top = y + (h - height / (double)PANGO_SCALE) / 2.0;
    sui_render_clip(id, x, y, w, h);
    color(cr, c);
    if (a == UINT64_MAX) {
        cairo_move_to(cr, x, top);
        pango_cairo_show_layout(cr, l);
        cairo_new_path(cr);
    } else if (a == b && b <= n) {
        PangoRectangle r;
        pango_layout_get_cursor_pos(l, (int)a, &r, NULL);
        cairo_rectangle(cr, x + r.x / (double)PANGO_SCALE, top + r.y / (double)PANGO_SCALE, 1, r.height / (double)PANGO_SCALE);
        cairo_fill(cr);
    } else if (a < b && b <= n) {
        int *ranges = NULL, count = 0;
        PangoLayoutLine *line = pango_layout_get_line_readonly(l, 0);
        pango_layout_line_get_x_ranges(line, (int)a, (int)b, &ranges, &count);
        for (int i = 0; i < count; i++) {
            cairo_rectangle(cr, x + ranges[i*2] / (double)PANGO_SCALE, top,
                (ranges[i*2+1] - ranges[i*2]) / (double)PANGO_SCALE, height / (double)PANGO_SCALE);
        }
        cairo_fill(cr);
        g_free(ranges);
    }
    sui_render_unclip(id);
    g_object_unref(l);
}
void sui_render_label(uint64_t id, float x, float y, float w, float h, const char *s, size_t n,
                      float size, uint32_t c, unsigned weight) {
    paint_text(id, x,y,w,h,s,n,UINT64_MAX,0,size,c,weight);
}
void sui_render_mark(uint64_t id, float x, float y, float w, float h, const char *s, size_t n,
                     uint64_t a, uint64_t b, float size, uint32_t c, unsigned weight) {
    paint_text(id, x,y,w,h,s,n,a,b,size,c,weight);
}

static uint64_t copy_utf8(const char *text, char *out, size_t cap) {
    if (!text) return 0;
    size_t n = strlen(text);
    if (n && n <= cap) memcpy(out, text, n);
    return n;
}
uint64_t sui_clipboard_read(uint64_t id, char *out, size_t cap) {
    if (!lookup(id)) return 0;
    char *s = gtk_clipboard_wait_for_text(gtk_clipboard_get(GDK_SELECTION_CLIPBOARD));
    uint64_t n = copy_utf8(s, out, cap);
    g_free(s);
    return n;
}
uint32_t sui_clipboard_write(uint64_t id, const char *s, size_t n) {
    if (!lookup(id) || n > INT_MAX) return 0;
    GtkClipboard *cb = gtk_clipboard_get(GDK_SELECTION_CLIPBOARD);
    gtk_clipboard_set_text(cb, n ? s : "", (int)n);
    gtk_clipboard_set_can_store(cb, NULL, 0);
    return 1;
}
uint64_t sui_file_dialog(uint64_t id, uint32_t save, char *out, size_t cap) {
    Window *w = lookup(id);
    if (!w) return 0;
    GtkFileChooserNative *dialog = gtk_file_chooser_native_new(save ? "Save" : "Open", GTK_WINDOW(w->win),
        save ? GTK_FILE_CHOOSER_ACTION_SAVE : GTK_FILE_CHOOSER_ACTION_OPEN, NULL, NULL);
    gtk_file_chooser_set_do_overwrite_confirmation(GTK_FILE_CHOOSER(dialog), TRUE);
    uint64_t n = 0;
    if (gtk_native_dialog_run(GTK_NATIVE_DIALOG(dialog)) == GTK_RESPONSE_ACCEPT) {
        char *path = gtk_file_chooser_get_filename(GTK_FILE_CHOOSER(dialog));
        char *utf8 = path ? g_filename_to_utf8(path, -1, NULL, NULL, NULL) : NULL;
        n = copy_utf8(utf8, out, cap);
        g_free(utf8);
        g_free(path);
    }
    g_object_unref(dialog);
    return n;
}
static void menu_choose(GtkWidget *item, uint32_t *result) {
    *result = GPOINTER_TO_UINT(g_object_get_data(G_OBJECT(item), "sui-index"));
}
static void menu_done(GtkWidget *menu, gboolean *done) { *done = TRUE; }
uint32_t sui_context_menu(uint64_t id, const char *labels, size_t n) {
    Window *w = lookup(id);
    if (!w || !w->trigger || !n || labels[n-1] != 0) return 0;
    GtkWidget *menu = g_object_ref_sink(gtk_menu_new());
    uint32_t result = 0, index = 0;
    gboolean done = FALSE;
    for (size_t i=0; i<n; i+=strlen(labels+i)+1) {
        GtkWidget *item = labels[i] ? gtk_menu_item_new_with_label(labels+i) : gtk_separator_menu_item_new();
        g_object_set_data(G_OBJECT(item), "sui-index", GUINT_TO_POINTER(++index));
        g_signal_connect(item, "activate", G_CALLBACK(menu_choose), &result);
        gtk_menu_shell_append(GTK_MENU_SHELL(menu), item);
    }
    g_signal_connect(menu, "selection-done", G_CALLBACK(menu_done), &done);
    gtk_widget_show_all(menu);
    gtk_menu_popup_at_pointer(GTK_MENU(menu), w->trigger);
    while (!done && gtk_widget_get_mapped(menu)) g_main_context_iteration(NULL, TRUE);
    gtk_widget_destroy(menu);
    g_object_unref(menu);
    return result;
}

// The accessibility objects are children of the drawing area, independent of pixels.
typedef struct { AtkObject parent; Semantic data; uint64_t id; gint index; } SuiNode;
typedef AtkObjectClass SuiNodeClass;
typedef struct { GtkWidgetAccessible parent; GPtrArray *children; } SuiAccessible;
typedef GtkWidgetAccessibleClass SuiAccessibleClass;
typedef GtkDrawingArea SuiArea;
typedef GtkDrawingAreaClass SuiAreaClass;

static gint actions(AtkAction *action) {
    SuiNode *n = (SuiNode *)action;
    return n->id && !(n->data.state & 2) &&
           (n->data.role == 1 || n->data.role == 4 || n->data.role == 6 || n->data.role == 7);
}
static const gchar *action_name(AtkAction *action, gint i) { return !i && actions(action) ? "activate" : NULL; }
static gboolean activate(AtkAction *action, gint i) {
    SuiNode *node = (SuiNode *)action;
    Window *w = lookup(node->id);
    if (!w || i || !actions(action)) return FALSE;
    emit(w, ACTIVATE, node->data.key, 0, 0, 0, 0, NULL);
    return TRUE;
}
static void action_init(AtkActionIface *iface) {
    iface->get_n_actions = actions;
    iface->get_name = action_name;
    iface->do_action = activate;
}
static void extents(AtkComponent *component, gint *x, gint *y, gint *width, gint *height, AtkCoordType coord) {
    SuiNode *node = (SuiNode *)component;
    Window *w = lookup(node->id);
    int ox = 0, oy = 0;
    if (w && coord == ATK_XY_SCREEN && gtk_widget_get_window(w->area))
        gdk_window_get_origin(gtk_widget_get_window(w->area), &ox, &oy);
    if (x) *x = ox + node->data.x;
    if (y) *y = oy + node->data.y;
    if (width) *width = node->data.width;
    if (height) *height = node->data.height;
}
static void component_init(AtkComponentIface *iface) { iface->get_extents = extents; }
G_DEFINE_TYPE_WITH_CODE(SuiNode, sui_node, ATK_TYPE_OBJECT,
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_ACTION, action_init)
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_COMPONENT, component_init))
G_DEFINE_TYPE(SuiAccessible, sui_accessible, GTK_TYPE_WIDGET_ACCESSIBLE)
G_DEFINE_TYPE(SuiArea, sui_area, GTK_TYPE_DRAWING_AREA)
static AtkStateSet *states(AtkObject *obj) {
    SuiNode *node = (SuiNode *)obj;
    AtkStateSet *s = atk_state_set_new();
    if (!node->id) { atk_state_set_add_state(s, ATK_STATE_DEFUNCT); return s; }
    atk_state_set_add_state(s, ATK_STATE_VISIBLE);
    atk_state_set_add_state(s, ATK_STATE_SHOWING);
    if (!(node->data.state & 2)) {
        atk_state_set_add_state(s, ATK_STATE_ENABLED);
        atk_state_set_add_state(s, ATK_STATE_SENSITIVE);
    }
    if (node->data.state & 1) atk_state_set_add_state(s, ATK_STATE_FOCUSED);
    if (node->data.state & 4) atk_state_set_add_state(s, ATK_STATE_CHECKED);
    if (node->data.state & 8) atk_state_set_add_state(s, ATK_STATE_SELECTED);
    if (node->data.state & 48) atk_state_set_add_state(s, ATK_STATE_EXPANDABLE);
    if (node->data.state & 16) atk_state_set_add_state(s, ATK_STATE_EXPANDED);
    if (node->data.role == 6 && !(node->data.state & 2)) atk_state_set_add_state(s, ATK_STATE_SELECTABLE);
    return s;
}
static gint node_index(AtkObject *obj) { return ((SuiNode *)obj)->index; }
static void sui_node_class_init(SuiNodeClass *klass) {
    (void)sui_node_parent_class;
    klass->ref_state_set = states;
    klass->get_index_in_parent = node_index;
}
static void sui_node_init(SuiNode *node) { node->index = -1; }
static gint child_count(AtkObject *obj) { return ((SuiAccessible *)obj)->children->len; }
static AtkObject *child_at(AtkObject *obj, gint i) {
    SuiAccessible *a = (SuiAccessible *)obj;
    if (i < 0 || (unsigned)i >= a->children->len) return NULL;
    return g_object_ref(g_ptr_array_index(a->children, i));
}
static void dispose_accessible(GObject *obj) {
    SuiAccessible *a = (SuiAccessible *)obj;
    g_clear_pointer(&a->children, g_ptr_array_unref);
    G_OBJECT_CLASS(sui_accessible_parent_class)->finalize(obj);
}
static void sui_accessible_class_init(SuiAccessibleClass *klass) {
    G_OBJECT_CLASS(klass)->finalize = dispose_accessible;
    ATK_OBJECT_CLASS(klass)->get_n_children = child_count;
    ATK_OBJECT_CLASS(klass)->ref_child = child_at;
}
static void sui_accessible_init(SuiAccessible *a) { a->children = g_ptr_array_new_with_free_func(g_object_unref); }
static void sui_area_class_init(SuiAreaClass *klass) {
    (void)sui_area_parent_class;
    gtk_widget_class_set_accessible_type(GTK_WIDGET_CLASS(klass), sui_accessible_get_type());
}
static void sui_area_init(SuiArea *area) { (void)area; }
static GtkWidget *new_area(void) { return g_object_new(sui_area_get_type(), NULL); }
static void remove_child(SuiAccessible *root, unsigned i) {
    SuiNode *node = g_ptr_array_steal_index(root->children, i);
    node->id = 0;
    node->index = -1;
    atk_object_set_parent(ATK_OBJECT(node), NULL);
    g_signal_emit_by_name(root, "children-changed::remove", i, node);
    g_object_unref(node);
}
uint32_t sui_accessibility_publish(uint64_t id, const Semantic *items, size_t count, const char *strings, size_t n) {
    Window *w = lookup(id);
    if (!w || count > INT_MAX || (count && (!strings || !items))) return 0;
    size_t off = 0;
    for (size_t i = 0; i < 2 * count; i++) {
        if (off >= n) return 0;
        const char *end = memchr(strings + off, 0, n - off);
        if (!end) return 0;
        off = end - strings + 1;
    }
    if (off != n) return 0;
    SuiAccessible *root = (SuiAccessible *)gtk_widget_get_accessible(w->area);
    static const AtkRole roles[] = { ATK_ROLE_UNKNOWN, ATK_ROLE_PUSH_BUTTON, ATK_ROLE_LABEL,
        ATK_ROLE_ENTRY, ATK_ROLE_CHECK_BOX, ATK_ROLE_LIST, ATK_ROLE_LIST_ITEM, ATK_ROLE_LINK,
        ATK_ROLE_SLIDER, ATK_ROLE_WINDOW };
    while (root->children->len > count) remove_child(root, root->children->len - 1);
    const char *p = strings;
    for (size_t i = 0; i < count; i++) {
        SuiNode *node = i < root->children->len ? g_ptr_array_index(root->children, i) : NULL;
        if (node && node->data.key != items[i].key) {
            remove_child(root, i);
            node = NULL;
        }
        gboolean fresh = !node;
        if (fresh) {
            node = g_object_new(sui_node_get_type(), NULL);
            atk_object_initialize(ATK_OBJECT(node), NULL);
            node->id = id;
            node->index = (int)i;
            atk_object_set_parent(ATK_OBJECT(node), ATK_OBJECT(root));
            g_ptr_array_insert(root->children, (int)i, node);
        }
        AtkObject *a = ATK_OBJECT(node);
        uint32_t changed = node->data.state ^ items[i].state;
        node->data = items[i];
        atk_object_set_role(a, roles[items[i].role < G_N_ELEMENTS(roles) ? items[i].role : 0]);
        atk_object_set_name(a, p);
        p += strlen(p) + 1;
        atk_object_set_description(a, p);
        p += strlen(p) + 1;
        if (fresh) g_signal_emit_by_name(root, "children-changed::add", (unsigned)i, a);
        if (changed & 1) atk_object_notify_state_change(a, ATK_STATE_FOCUSED, !!(items[i].state & 1));
        if (changed & 2) atk_object_notify_state_change(a, ATK_STATE_ENABLED, !(items[i].state & 2));
        if (changed & 4) atk_object_notify_state_change(a, ATK_STATE_CHECKED, !!(items[i].state & 4));
        if (changed & 8) atk_object_notify_state_change(a, ATK_STATE_SELECTED, !!(items[i].state & 8));
        if (changed & 16) atk_object_notify_state_change(a, ATK_STATE_EXPANDED, !!(items[i].state & 16));
    }
    return 1;
}
