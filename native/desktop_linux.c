// GTK 3 platform bindings, for one GLib main context on the UI thread.
// BLOOD owns state, input routing, composition, layout and the display list.
#ifndef _POSIX_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#endif
#include "window.h"
#include <gtk/gtk.h>
#include <gtk/gtk-a11y.h>
#ifdef GDK_WINDOWING_WAYLAND
#include <gdk/gdkwayland.h>
#endif
#include <pango/pangocairo.h>
#include <pango/pangofc-fontmap.h>
#include <hb-ot.h>
#include <cairo-ft.h>
#include <freetype/ftdriver.h>
#include <freetype/ftmodapi.h>
#include <math.h>
#include <limits.h>
#include <string.h>

// Keep the app font and its fallback configuration private to SaltyUI.
// Do not change the process default font map used by native GTK dialogs.
static struct {
    PangoFontMap *map;
    cairo_font_options_t *options;
    FcCharSet *coverage;
    char *family, *variable_file;
    float tracking, display_at, display_em, optical;
    gboolean in_use;
} face;

// A host can provide static faces with the same family name. Prefer the
// requested weight-variable file on our map and retain system fallback.
static void prefer_variable_file(FcPattern *pattern, gpointer file) {
    FcPatternDel(pattern,FC_FILE);
    FcPatternAddString(pattern,FC_FILE,file);
}

// Pango otherwise derives opsz from point size. Use the font's own default
// for plain installation and reserve automatic optical sizing for authored
// tracking. Only fonts with TrueType instructions get full grid fitting.
static void font_defaults(hb_face_t *font) {
    hb_ot_var_axis_info_t axis;
    if (hb_ot_var_find_axis_info(font,HB_OT_TAG_VAR_AXIS_OPTICAL_SIZE,&axis))
        face.optical = axis.default_value;
    hb_blob_t *program = hb_face_reference_table(font,HB_TAG('f','p','g','m'));
    gboolean hinted = hb_blob_get_length(program) > 0;
    face.options = cairo_font_options_create();
    cairo_font_options_set_hint_metrics(face.options,CAIRO_HINT_METRICS_OFF);
    cairo_font_options_set_hint_style(face.options,hinted ? CAIRO_HINT_STYLE_FULL : CAIRO_HINT_STYLE_SLIGHT);
    hb_blob_destroy(program);
}

static void font_info(const char *file) {
    hb_blob_t *blob = hb_blob_create_from_file(file);
    hb_face_t *font = hb_face_create(blob,0);
    hb_ot_var_axis_info_t weight;
    if (hb_ot_var_find_axis_info(font,HB_OT_TAG_VAR_AXIS_WEIGHT,&weight)) {
        face.variable_file = g_strdup(file);
        pango_fc_font_map_set_default_substitute(PANGO_FC_FONT_MAP(face.map),
            prefer_variable_file,face.variable_file,NULL);
    }
    if (!face.tracking && !face.display_at && !face.display_em) font_defaults(font);
    hb_face_destroy(font);
    hb_blob_destroy(blob);
}

uint32_t sui_render_install_font(const char *path, size_t n, float tracking, float at, float em) {
    if (face.in_use || face.map || !path || !n || n >= 32768 || !g_utf8_validate(path,n,NULL) ||
        !isfinite(tracking) || !isfinite(at) || !isfinite(em) || at < 0) return 0;
    char *input = g_strndup(path,n);
    char *file = g_canonicalize_filename(input,NULL);
    g_free(input);
    FcConfig *config = FcInitLoadConfigAndFonts();
    FcFontSet *fonts = config && FcConfigAppFontAddFile(config,(const FcChar8 *)file)
        ? FcConfigGetFonts(config,FcSetApplication) : NULL;
    FcChar8 *family = NULL;
    if (fonts && fonts->nfont && FcPatternGetString(fonts->fonts[0],FC_FAMILY,0,&family) == FcResultMatch) {
        PangoFontMap *map = pango_cairo_font_map_new_for_font_type(CAIRO_FONT_TYPE_FT);
        if (map) {
            pango_fc_font_map_set_config(PANGO_FC_FONT_MAP(map),config);
            face.map = map;
            face.family = g_strdup((const char *)family);
            face.tracking = tracking;
            face.display_at = at;
            face.display_em = em;
            font_info(file);
            // The private map retains the application font configuration.
            FcCharSet *coverage;
            if (face.options && FcPatternGetCharSet(fonts->fonts[0],FC_CHARSET,0,&coverage) == FcResultMatch &&
                FcCharSetHasChar(coverage,' ')) face.coverage = coverage;
        }
    }
    g_free(file);
    if (config) FcConfigDestroy(config);
    return face.map != NULL;
}

typedef struct {
    uint64_t id;
    GtkWidget *win, *area;
    GHashTable *pictures;
    GQueue recent_pictures;
    gsize picture_bytes;
    GtkIMContext *im;
    GHashTable *keys_down;
    GHashTable *wayland_buttons;
    gboolean composing, masked, present_drag;
    cairo_surface_t *surface;
    cairo_t *cr;
    int width, height, scale;
    GdkEvent *trigger;
    guint placement_idle;
    char *last_placement;
    int placement_scale;
} Window;
typedef struct { SuiEvent packet; uint32_t length; char bytes[]; } Message;
_Static_assert(sizeof(SemanticEntry) == 32, "SemanticEntry ABI");
uint32_t sui_accessibility_publish(uint64_t id, const SemanticEntry *items, size_t count, const char *strings, size_t n);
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
    if ((kind == KEY_DOWN || kind == KEY_UP) && (state & (GDK_SUPER_MASK | GDK_MOD4_MASK))) mods |= 16;
    if (kind == POINTER_DOWN && w->trigger) {
        // The triggering button event owns this borrowed device. A
        // touchscreen can deliver an emulated primary button via GTK.
        GdkDevice *source = gdk_event_get_source_device(w->trigger);
        if (source && gdk_device_get_source(source) == GDK_SOURCE_TOUCHSCREEN) mods |= 32;
    }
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
    case GDK_KEY_KP_Tab: case GDK_KEY_ISO_Left_Tab: case GDK_KEY_Tab: return 9;
    case GDK_KEY_KP_Enter: case GDK_KEY_Return: return 13;
    case GDK_KEY_Shift_L: case GDK_KEY_Shift_R: return 16;
    case GDK_KEY_Control_L: case GDK_KEY_Control_R: return 17;
    case GDK_KEY_Alt_L: case GDK_KEY_Alt_R: return 18;
    case GDK_KEY_Escape: return 27;
    case GDK_KEY_space: case GDK_KEY_KP_Space: return 32;
    case GDK_KEY_KP_Page_Up: case GDK_KEY_Page_Up: return 33;
    case GDK_KEY_KP_Page_Down: case GDK_KEY_Page_Down: return 34;
    case GDK_KEY_KP_End: case GDK_KEY_End: return 35;
    case GDK_KEY_KP_Home: case GDK_KEY_Home: return 36;
    case GDK_KEY_KP_Left: case GDK_KEY_Left: return 37;
    case GDK_KEY_KP_Up: case GDK_KEY_Up: return 38;
    case GDK_KEY_KP_Right: case GDK_KEY_Right: return 39;
    case GDK_KEY_KP_Down: case GDK_KEY_Down: return 40;
    case GDK_KEY_Print: return 44;
    case GDK_KEY_KP_Insert: case GDK_KEY_Insert: return 45;
    case GDK_KEY_KP_Delete: case GDK_KEY_Delete: return 46;
    case GDK_KEY_Super_L: return 91;
    case GDK_KEY_Super_R: return 92;
    case GDK_KEY_Menu: return 93;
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
        // GDK supplies the modifier mask before the transition. Keep the
        // original event for the IM and report the chord visible after it.
        GdkModifierType changed = key == 16 ? GDK_SHIFT_MASK : key == 17 ? GDK_CONTROL_MASK :
            key == 18 ? GDK_MOD1_MASK : (key == 91 || key == 92) ? GDK_SUPER_MASK | GDK_MOD4_MASK : 0;
        if (kind == KEY_DOWN) mods |= changed;
        else mods &= ~changed;
        // GDK sends another press for a held key. Track the physical key
        // before filtering, since the IM can consume either edge.
        gboolean repeat = FALSE;
        if (e->hardware_keycode) {
            gpointer code = GUINT_TO_POINTER(e->hardware_keycode);
            if (kind == KEY_DOWN) {
                if (!w->keys_down) w->keys_down = g_hash_table_new(g_direct_hash,g_direct_equal);
                repeat = !g_hash_table_add(w->keys_down,code);
            } else if (w->keys_down) g_hash_table_remove(w->keys_down,code);
        }
        // GTK's simple input context consumes printable keys, including Space.
        // Preserve button activation without sending candidate keys to the app.
        gboolean printable = !w->composing && (key == 32 || (key >= 48 && key <= 90) || key >= 186);
        if (printable) emit(w, kind, key, 0, 0, repeat, mods, NULL);
        if (gtk_im_context_filter_keypress(w->im, e)) return TRUE;
        if (!printable) emit(w, kind, key, 0, 0, repeat, mods, NULL);
        break;
    }
    case GDK_FOCUS_CHANGE:
        if (event->focus_change.in) { gtk_im_context_focus_in(w->im); signal_only(w, FOCUS_IN); }
        else {
            g_clear_pointer(&w->keys_down,g_hash_table_unref);
            gtk_im_context_focus_out(w->im);
            w->composing = FALSE;
            signal_only(w, FOCUS_OUT);
        }
        return FALSE;
    case GDK_BUTTON_PRESS: case GDK_BUTTON_RELEASE: {
        if (w->trigger) gdk_event_free(w->trigger);
        // A popup trigger needs a GdkWindow. Copying a windowless button
        // event asks GDK for the default display, which may not exist.
        w->trigger = event->button.window ? gdk_event_copy(event) : NULL;
        guint b = event->button.button;
        if (w->wayland_buttons) {
            if (event->type == GDK_BUTTON_PRESS)
                g_hash_table_add(w->wayland_buttons, GUINT_TO_POINTER(b));
            else
                g_hash_table_remove(w->wayland_buttons, GUINT_TO_POINTER(b));
        }
        emit(w, event->type == GDK_BUTTON_PRESS ? POINTER_DOWN : POINTER_UP,
             b == 3 ? 2 : b == 2 ? 3 : b, x, y, 0, mods, NULL);
        break;
    }
    case GDK_MOTION_NOTIFY: emit(w, POINTER_MOVE, 0, x, y, 0, mods, NULL); break;
    case GDK_LEAVE_NOTIFY:
        // Rune 4db55851 unix/wayland/seat/pointer.rs. A real surface leave
        // ends an implicit Wayland grab. GTK also synthesizes crossings for
        // child widgets and grabs, which must keep the press alive.
        if (w->wayland_buttons && event->crossing.mode == GDK_CROSSING_NORMAL &&
            event->crossing.detail != GDK_NOTIFY_INFERIOR && g_hash_table_size(w->wayland_buttons)) {
            g_hash_table_remove_all(w->wayland_buttons);
            signal_only(w, CANCEL_POINTER);
        }
        signal_only(w, POINTER_LEAVE);
        break;
    case GDK_GRAB_BROKEN:
        if (event->grab_broken.keyboard) return FALSE;
        if (w->wayland_buttons) g_hash_table_remove_all(w->wayland_buttons);
        signal_only(w, CANCEL_POINTER);
        break;
    case GDK_SCROLL: {
        GdkEventScroll *e = &event->scroll;
        double dy = e->direction == GDK_SCROLL_SMOOTH ? -e->delta_y :
                    e->direction == GDK_SCROLL_UP ? 1 : e->direction == GDK_SCROLL_DOWN ? -1 : 0;
        if (dy) emit(w, WHEEL, e->direction == GDK_SCROLL_SMOOTH, x, y, dy, mods, NULL);
        break;
    }
    default: return FALSE;
    }
    return TRUE;
}

static void preedit(GtkIMContext *im, Window *w) {
    if (w->masked) return;
    char *text = NULL;
    gint cursor = -1;
    gtk_im_context_get_preedit_string(im, &text, NULL, &cursor);
    w->composing = text && *text;
    // GTK counts characters. Zero in the packet means no cursor was supplied.
    uint64_t key = 0;
    if (w->composing && cursor >= 0 && cursor <= g_utf8_strlen(text,-1))
        key = (uint64_t)(g_utf8_offset_to_pointer(text,cursor)-text) + 1;
    emit(w, COMPOSING, key, 0, 0, 0, 0, text);
    g_free(text);
}
static void commit(GtkIMContext *im, const char *text, Window *w) {
    // A commit may arrive without a final empty preedit-changed signal.
    w->composing = FALSE;
    if (text && *text && (unsigned char)text[0] >= 32 && *text != 127)
        emit(w, TEXT_INPUT, 0, 0, 0, 0, 0, text);
}
static void set_masked(Window *w, gboolean masked) {
    if (masked == w->masked) return;
    // Switching input purpose can flush the old preedit. Do not send either
    // reset callback to a different field.
    w->masked = masked;
    w->composing = FALSE;
    g_signal_handlers_block_matched(w->im,G_SIGNAL_MATCH_DATA,0,0,NULL,NULL,w);
    gtk_im_context_reset(w->im);
    g_object_set(w->im,"input-purpose",masked ? GTK_INPUT_PURPOSE_PASSWORD : GTK_INPUT_PURPOSE_FREE_FORM,NULL);
    g_signal_handlers_unblock_matched(w->im,G_SIGNAL_MATCH_DATA,0,0,NULL,NULL,w);
}
// Select the first supported destination format. URI targets precede plain text.
// GTK_DEST_DEFAULT_DROP would finish the operation before checking the payload.
static gboolean request_drop(GtkWidget *area, GdkDragContext *drag, int x, int y, unsigned time, Window *w) {
    GdkAtom target = gtk_drag_dest_find_target(area, drag, NULL);
    if (target == GDK_NONE) return FALSE;
    gtk_drag_get_data(area, drag, target, time);
    return TRUE;
}

static gboolean drop_uris(Window *w, int x, int y, char **uris) {
    gboolean accepted = FALSE;
    for (int i = 0; uris && uris[i]; ++i) {
        if (g_ascii_strncasecmp(uris[i], "file://", 7)) continue;
        // Trim URI delimiters before GLib decodes escaped filename bytes.
        const char *suffix = strpbrk(uris[i], "?#");
        char *base = suffix ? g_strndup(uris[i], suffix - uris[i]) : NULL;
        char *host = NULL;
        char *path = g_filename_from_uri(base ? base : uris[i], &host, NULL);
        g_free(base);
        gboolean local = !host || !*host || !g_ascii_strcasecmp(host, "localhost");
        g_free(host);
        if (!local) { g_free(path); continue; }
        if (!path) continue;
        char *utf8 = g_filename_to_utf8(path, -1, NULL, NULL, NULL);
        if (utf8) {
            emit(w, DROP_PATH, 0, x, y, 0, 0, utf8);
            accepted = TRUE;
        }
        g_free(utf8);
        g_free(path);
    }
    return accepted;
}

static gboolean drop_selection(Window *w, int x, int y, GtkSelectionData *data) {
    if (gtk_selection_data_get_target(data) == gdk_atom_intern_static_string("text/uri-list")) {
        char **uris = gtk_selection_data_get_uris(data);
        gboolean accepted = drop_uris(w, x, y, uris);
        g_strfreev(uris);
        return accepted;
    }
    guchar *text = gtk_selection_data_get_text(data);
    if (!text) return FALSE;
    emit(w, DROP_TEXT, 0, x, y, 0, 0, (char *)text);
    g_free(text);
    return TRUE;
}

static void dropped(GtkWidget *area, GdkDragContext *drag, int x, int y, GtkSelectionData *data,
                    unsigned info, unsigned time, Window *w) {
    gboolean accepted = drop_selection(w, x, y, data);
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
    face.in_use = TRUE;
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
    gtk_drag_dest_set(w->area, GTK_DEST_DEFAULT_MOTION | GTK_DEST_DEFAULT_HIGHLIGHT, NULL, 0, GDK_ACTION_COPY);
    gtk_drag_dest_add_uri_targets(w->area);
#ifdef GDK_WINDOWING_WAYLAND
    if (GDK_IS_WAYLAND_DISPLAY(gtk_widget_get_display(w->area))) {
        w->wayland_buttons = g_hash_table_new(g_direct_hash, g_direct_equal);
        gtk_drag_dest_add_text_targets(w->area);
    }
#endif
    g_signal_connect(w->area, "drag-drop", G_CALLBACK(request_drop), w);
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
// X11 exposes the outer frame and the client origin in GTK logical pixels.
// Sample once at idle after the pending configure, scale and state signals.
static gboolean placement_idle(gpointer data) {
    Window *w = data;
    w->placement_idle = 0;
    GdkWindow *window = gtk_widget_get_window(w->win);
    if (!window || !gtk_widget_get_mapped(w->win) || w->width <= 0 || w->height <= 0)
        return G_SOURCE_REMOVE;
    GdkMonitor *monitor = gdk_display_get_monitor_at_window(gdk_window_get_display(window), window);
    if (!monitor) return G_SOURCE_REMOVE;
    GdkRectangle frame, display, work;
    int x, y;
    gdk_window_get_frame_extents(window, &frame);
    if (!gdk_window_get_origin(window, &x, &y)) return G_SOURCE_REMOVE;
    gdk_monitor_get_geometry(monitor, &display);
    gdk_monitor_get_workarea(monitor, &work);
    if (work.width <= 0 || work.height <= 0) work = display;
    GdkWindowState state = gdk_window_get_state(window);
    int flags = (state & GDK_WINDOW_STATE_MAXIMIZED ? 1 : 0) |
                (state & GDK_WINDOW_STATE_ICONIFIED ? 2 : 0) |
                (state & GDK_WINDOW_STATE_FULLSCREEN ? 4 : 0);
    char text[256];
    g_snprintf(text, sizeof(text), "[%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d]",
        frame.x, frame.y, x, y, w->width, w->height,
        display.x, display.y, display.width, display.height,
        work.x, work.y, work.width, work.height, flags);
    if (w->placement_scale != w->scale || g_strcmp0(text, w->last_placement)) {
        g_free(w->last_placement);
        w->last_placement = g_strdup(text);
        w->placement_scale = w->scale;
        emit(w, WINDOW_PLACEMENT, 0, 0, 0, 0, 0, text);
    }
    return G_SOURCE_REMOVE;
}

static void queue_placement(Window *w) {
    if (!w->placement_idle && lookup(w->id)) w->placement_idle = g_idle_add(placement_idle, w);
}

static gboolean placement_event(GtkWidget *widget, GdkEvent *event, Window *w) {
    if (event->type == GDK_CONFIGURE || event->type == GDK_WINDOW_STATE || event->type == GDK_MAP)
        queue_placement(w);
    return FALSE;
}

static void placement_scale_changed(GtkWidget *widget, GParamSpec *spec, Window *w) {
    queue_placement(w);
}

uint64_t sui_open_config(const char *title, size_t len, int32_t width, int32_t height, uint32_t flags) {
    uint64_t id = sui_open(title, len, width, height);
    Window *w = lookup(id);
    if (!w || !(flags & 16)) return id;
    if (!g_str_equal(G_OBJECT_TYPE_NAME(gtk_widget_get_display(w->win)), "GdkX11Display")) return id;
    g_signal_connect(w->win, "event", G_CALLBACK(placement_event), w);
    g_signal_connect(w->area, "notify::scale-factor", G_CALLBACK(placement_scale_changed), w);
    queue_placement(w);
    return id;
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
    if (action == 5) {
        // gtk_window_present also shows hidden windows. Only restore visible ones.
        if (!gtk_widget_get_visible(w->win)) return;
        gtk_window_deiconify(win);
        gtk_window_present_with_time(win, gtk_get_current_event_time());
        return;
    }
    if (action == 1) gtk_window_iconify(win);
    else if (gtk_window_is_maximized(win)) gtk_window_unmaximize(win);
    else gtk_window_maximize(win);
}
void sui_close(uint64_t id) {
    Window *w = lookup(id);
    if (!w) return;
    sui_accessibility_publish(id, NULL, 0, NULL, 0);
    g_hash_table_remove(windows, GSIZE_TO_POINTER((gsize)id));
    if (w->placement_idle) g_source_remove(w->placement_idle);
    g_free(w->last_placement);
    gtk_im_context_set_client_window(w->im, NULL);
    gtk_widget_destroy(w->win);
    g_object_unref(w->im);
    g_clear_pointer(&w->keys_down,g_hash_table_unref);
    g_clear_pointer(&w->wayland_buttons,g_hash_table_unref);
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
    w->present_drag = FALSE;
    w->cr = cairo_create(w->surface);
    cairo_set_operator(w->cr, CAIRO_OPERATOR_SOURCE);
    color(w->cr, bg);
    cairo_paint(w->cr);
    cairo_set_operator(w->cr, CAIRO_OPERATOR_OVER);
    return 1;
}

// During capture GTK can defer a queued draw until the next frame clock tick.
// Only submit directly when the X11 toplevel is exactly the drawing area.
// Keep the backing surface for subsequent GTK exposes.
static gboolean present_drag_frame(Window *w) {
    if (!w->area || !gtk_widget_get_mapped(w->area)) return FALSE;
    GdkWindow *root = gtk_widget_get_window(w->win);
    if (!root || !gdk_window_is_viewable(root) ||
        gdk_window_get_width(root) != w->width || gdk_window_get_height(root) != w->height ||
        gdk_window_get_scale_factor(root) != w->scale) return FALSE;
    GdkDisplay *display = gdk_window_get_display(root);
    GType x11 = g_type_from_name("GdkX11Display");
    if (!x11 || !G_TYPE_CHECK_INSTANCE_TYPE(display,x11)) return FALSE;
    cairo_rectangle_int_t rect = {0,0,w->width,w->height};
    cairo_region_t *region = cairo_region_create_rectangle(&rect);
    GdkDrawingContext *frame = gdk_window_begin_draw_frame(root,region);
    cairo_region_destroy(region);
    if (!frame) return FALSE;
    cairo_t *cr = gdk_drawing_context_get_cairo_context(frame);
    draw(w->area,cr,w);
    gboolean ok = cairo_status(cr) == CAIRO_STATUS_SUCCESS;
    gdk_window_end_draw_frame(root,frame);
    gdk_display_flush(display);
    return ok;
}

uint32_t sui_render_end(uint64_t id) {
    Window *w = lookup(id);
    if (!w || !w->cr) return 0;
    gboolean ok = cairo_status(w->cr) == CAIRO_STATUS_SUCCESS;
    cairo_destroy(w->cr);
    w->cr = NULL;
    if (ok && w->present_drag && present_drag_frame(w)) return 1;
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
static void track_layout(PangoLayout *line, double width) {
    PangoAttrList *attrs = pango_attr_list_new();
    int spacing = (int)CLAMP(width*PANGO_SCALE, G_MININT, G_MAXINT);
    const char *text = pango_layout_get_text(line);
    if (g_str_is_ascii(text)) {
        pango_attr_list_insert(attrs,pango_attr_letter_spacing_new(spacing));
    } else {
        // Rune 4db55851 engine/shaper/mod.rs is_cursive_script (MIT).
        // Use Pango's resolved script runs so inherited marks stay attached.
        PangoScriptIter *it = pango_script_iter_new(text,-1);
        do {
            const char *start, *end;
            PangoScript script;
            pango_script_iter_get_range(it,&start,&end,&script);
            switch ((GUnicodeScript)script) {
                case G_UNICODE_SCRIPT_ARABIC:
                case G_UNICODE_SCRIPT_HANIFI_ROHINGYA:
                case G_UNICODE_SCRIPT_MANDAIC:
                case G_UNICODE_SCRIPT_MONGOLIAN:
                case G_UNICODE_SCRIPT_NKO:
                case G_UNICODE_SCRIPT_PHAGS_PA:
                case G_UNICODE_SCRIPT_SYRIAC:
                    continue;
                default: break;
            }
            PangoAttribute *gap = pango_attr_letter_spacing_new(spacing);
            gap->start_index = start-text;
            gap->end_index = end-text;
            pango_attr_list_insert(attrs,gap);
        } while (pango_script_iter_next(it));
        pango_script_iter_free(it);
    }
    pango_layout_set_attributes(line,attrs);
    pango_attr_list_unref(attrs);
}

// A neighboring fallback run can give ordinary spaces a different advance.
// Keep the installed face for those spaces without changing the script run.
static void primary_spaces(PangoLayout *line, const char *s, size_t n) {
    PangoAttrList *attrs = NULL;
    for (size_t i = 1; i < n; ++i) {
        if (s[i] != ' ' || (unsigned char)s[i-1] < 128) continue;
        const char *prev = g_utf8_find_prev_char(s,s+i);
        if (!prev) continue;
        gunichar c = g_utf8_get_char_validated(prev,s+i-prev);
        if (c > 0x10ffff || FcCharSetHasChar(face.coverage,c)) continue;
        size_t first = i;
        while (i+1 < n && s[i+1] == ' ') ++i;
        if (i+1 < n && (unsigned char)s[i+1] >= 128) {
            // Do not put an attribute boundary inside a marked space.
            gunichar next = g_utf8_get_char_validated(s+i+1,n-i-1);
            if (next > 0x10ffff || g_unichar_ismark(next) || next == 0x200d) continue;
        }
        PangoAttribute *space = pango_attr_fallback_new(FALSE);
        space->start_index = first;
        space->end_index = i+1;
        if (!attrs) {
            PangoAttrList *existing = pango_layout_get_attributes(line);
            attrs = existing ? pango_attr_list_copy(existing) : pango_attr_list_new();
        }
        pango_attr_list_insert(attrs,space);
    }
    if (attrs) {
        pango_layout_set_attributes(line,attrs);
        pango_attr_list_unref(attrs);
    }
}

static PangoLayout *layout(cairo_t *cr, const char *s, size_t n, float size, unsigned weight, const float *tracking);

// Respect the original GTK and explicit serif/mono contexts.
static gboolean grid_text(PangoLayout *line) {
    return face.options && pango_context_get_font_map(pango_layout_get_context(line)) == face.map;
}

// Rune 4db55851 (MIT) rounds ascent and descent independently and floors
// the half-leading. Keep fallback glyphs on the primary face's baseline.
static void primary_metrics(PangoLayout *line, double scale, double *ascent, double *descent) {
    PangoFontMetrics *m = pango_context_get_metrics(pango_layout_get_context(line),
        pango_layout_get_font_description(line),NULL);
    *ascent = round(pango_font_metrics_get_ascent(m)*scale/PANGO_SCALE);
    *descent = round(pango_font_metrics_get_descent(m)*scale/PANGO_SCALE);
    pango_font_metrics_unref(m);
}

static double label_top(cairo_t *cr, PangoLayout *line, double y, double h, double height) {
    if (!grid_text(line)) return y + (h-height)*0.5;
    double sx,sy,ascent,descent;
    cairo_surface_get_device_scale(cairo_get_target(cr),&sx,&sy);
    primary_metrics(line,sy,&ascent,&descent);
    double leading = floor((h*sy-ascent-descent)*0.5);
    double base = pango_layout_get_baseline(line)/(double)PANGO_SCALE;
    double pixel = round(y*sy)+ascent+leading;
    // Tight line boxes can cut off accents or a taller fallback script.
    PangoRectangle ink;
    pango_layout_get_extents(line,&ink,NULL);
    double first = round(y*sy) + ceil((base - ink.y/(double)PANGO_SCALE)*sy);
    double last = round((y+h)*sy) + floor((base - (ink.y+ink.height)/(double)PANGO_SCALE)*sy);
    pixel = first <= last ? CLAMP(pixel,first,last) : round((first+last)*0.5);
    return pixel/sy-base;
}

// FreeType's increase-x-height example uses 14 pixels per em. At 13 px the
// bundled Inter variable face otherwise loses two rows on capitals.
enum { SMALL_PPEM_LIMIT = 14 };

// Cairo may share a FreeType face across font maps. Restrict the adjustment
// to the installed file, excluding fallback runs, and restore it after paint.
static cairo_scaled_font_t *small_face(PangoLayout *layout) {
    if (!face.variable_file || !grid_text(layout) || face.optical <= 0 ||
        cairo_font_options_get_hint_style(face.options) != CAIRO_HINT_STYLE_SLIGHT ||
        pango_font_description_get_size(pango_layout_get_font_description(layout)) > SMALL_PPEM_LIMIT*PANGO_SCALE)
        return NULL;
    PangoLayoutLine *line = pango_layout_get_line_readonly(layout,0);
    for (GSList *run = line ? line->runs : NULL; run; run = run->next) {
        PangoFont *font = ((PangoLayoutRun *)run->data)->item->analysis.font;
        FcPattern *pattern = pango_fc_font_get_pattern(PANGO_FC_FONT(font));
        FcChar8 *file = NULL;
        if (pattern && FcPatternGetString(pattern,FC_FILE,0,&file) == FcResultMatch &&
            !strcmp((const char *)file,face.variable_file))
            return pango_cairo_font_get_scaled_font(PANGO_CAIRO_FONT(font));
    }
    return NULL;
}

static gboolean x_height(cairo_scaled_font_t *font, FT_UInt limit, FT_UInt *old) {
    FT_Face ft = cairo_ft_scaled_font_lock_face(font);
    if (!ft) return FALSE;
    FT_Prop_IncreaseXHeight x = {ft,0};
    FT_Library lib = ft->glyph->library;
    gboolean ok = !old || !FT_Property_Get(lib,"autofitter","increase-x-height",&x);
    if (ok) {
        if (old) *old = x.limit;
        x.limit = limit;
        ok = !FT_Property_Set(lib,"autofitter","increase-x-height",&x);
    }
    cairo_ft_scaled_font_unlock_face(font);
    return ok;
}

static void show_label(cairo_t *cr, PangoLayout *line, double x, double y, double h, int height) {
    cairo_move_to(cr,x,label_top(cr,line,y,h,height/(double)PANGO_SCALE));
    cairo_scaled_font_t *font = small_face(line);
    FT_UInt old;
    gboolean changed = font && x_height(font,SMALL_PPEM_LIMIT,&old);
    pango_cairo_show_layout(cr,line);
    if (changed) x_height(font,old,NULL);
    cairo_new_path(cr);
}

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

static PangoLayout *layout(cairo_t *cr, const char *s, size_t n, float size, unsigned weight, const float *tracking) {
    if (n > INT_MAX || !(size > 0) || size > 100000) return NULL;
    face.in_use = TRUE;
    const unsigned family = weight & 0xfffff000u;
    const gboolean serif = family == 0x53551000u, mono = family == 0x53552000u;
    const gboolean custom = face.map && !serif && !mono;
    PangoContext *ctx = pango_font_map_create_context(custom ? face.map : pango_cairo_font_map_get_default());
    if (cr) pango_cairo_update_context(cr,ctx);
    if (custom) {
        pango_context_set_round_glyph_positions(ctx,FALSE);
        if (face.options) pango_cairo_context_set_font_options(ctx,face.options);
    }
    PangoLayout *l = pango_layout_new(ctx);
    g_object_unref(ctx);
    PangoFontDescription *font = pango_font_description_new();
    pango_font_description_set_family(font,serif ? "serif" : mono ? "monospace" : custom ? face.family : "sans-serif");
    if (serif || mono) weight &= 0xfffu;
    if (!weight || weight > 999) weight = PANGO_WEIGHT_NORMAL;
    pango_font_description_set_weight(font,(PangoWeight)weight);
    if (custom) {
        char axes[64], optical[G_ASCII_DTOSTR_BUF_SIZE];
        g_ascii_dtostr(optical,sizeof optical,face.optical > 0 ? face.optical : size);
        g_snprintf(axes,sizeof axes,"wght=%u,opsz=%s",weight,optical);
        pango_font_description_set_variations(font,axes);
    }
    pango_layout_set_text(l, n ? s : "", (int)n);
    // Explicit spacing replaces the face default, as in DirectWrite.
    if (tracking) track_layout(l,*tracking);
    else if (custom) {
        double spacing = face.display_at > 0 && size >= face.display_at ? (double)size * face.display_em : face.tracking;
        if (spacing != 0) track_layout(l,spacing);
    }
    if (custom && face.coverage && s) primary_spaces(l,s,n);
    pango_font_description_set_absolute_size(font, size * PANGO_SCALE);
    pango_layout_set_font_description(l, font);
    pango_font_description_free(font);
    return l;
}

typedef struct { float width, height, baseline; } Metrics;
uint32_t sui_render_tracked_metrics(const char *s, size_t n, float size, uint32_t weight, float tracking, Metrics *out) {
    if (!isfinite(tracking)) return 0;
    PangoLayout *l = layout(NULL, s, n, size, weight, tracking != 0 ? &tracking : NULL);
    if (!l) return 0;
    gboolean ok = out && pango_layout_get_line_count(l) == 1;
    if (ok) {
        int w, h;
        pango_layout_get_size(l, &w, &h);
        *out = (Metrics){w / (float)PANGO_SCALE, h / (float)PANGO_SCALE, pango_layout_get_baseline(l) / (float)PANGO_SCALE};
        if (grid_text(l) && out->baseline >= 0.5f) {
            out->height = roundf(out->baseline) + roundf(out->height-out->baseline);
            out->baseline = roundf(out->baseline);
        }
    }
    g_object_unref(l);
    return ok;
}
uint32_t sui_render_metrics(const char *s, size_t n, float size, unsigned weight, Metrics *out) {
    return sui_render_tracked_metrics(s,n,size,weight,0,out);
}
uint64_t sui_render_hit(const char *s, size_t n, float size, unsigned weight, float x) {
    PangoLayout *l = layout(NULL, s, n, size, weight, NULL);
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
// Keep the insertion bar and candidate anchor stable when a cursor crosses
// a fallback run. Geometry is in DIPs on both the paint and measurement paths.
static SuiCaret insertion_bar(PangoLayout *line, int byte, float h, int height) {
    PangoRectangle r;
    pango_layout_get_cursor_pos(line,byte,&r,NULL);
    SuiCaret bar = {r.x/(float)PANGO_SCALE,
        (h-height/(float)PANGO_SCALE)*0.5f+r.y/(float)PANGO_SCALE,r.height/(float)PANGO_SCALE};
    if (grid_text(line) && pango_layout_get_line_count(line) == 1) {
        double ascent,descent;
        primary_metrics(line,1,&ascent,&descent);
        // A fallback can reserve far more space than its actual glyphs use.
        // Extend the primary line only for ink outside its ascent or descent.
        PangoRectangle ink;
        pango_layout_get_extents(line,&ink,NULL);
        double base = pango_layout_get_baseline(line);
        double extent = fmax(ascent,ceil((base-ink.y)/PANGO_SCALE)) +
            fmax(descent,ceil((ink.y-base+ink.height)/PANGO_SCALE));
        if (extent > 0) { bar.height = extent; bar.y = (h-bar.height)*0.5f; }
    }
    return bar;
}

uint32_t sui_render_caret(float w, float h, const char *s, size_t n, uint64_t byte,
                          float size, uint32_t weight, SuiCaret *out) {
    if (!out || (!s && n) || !(w > 0) || !(h > 0) || byte > n || n > INT_MAX ||
        (byte < n && ((unsigned char)s[byte] & 192) == 128)) return 0;
    PangoLayout *l = layout(NULL, s, n, size, weight, NULL);
    if (!l) return 0;
    gboolean ok = pango_layout_get_line_count(l) == 1 && byte <= strlen(pango_layout_get_text(l));
    if (ok) {
        int height;
        pango_layout_get_size(l, NULL, &height);
        *out = insertion_bar(l,(int)byte,h,height);
    }
    g_object_unref(l);
    return ok;
}
uint32_t sui_render_cursor_stops(const char *s, size_t n, float size, unsigned weight,
        const uint64_t *offsets, size_t count, float *positions, size_t capacity) {
    if (!sui_cursor_request(s,n,size,offsets,count,positions,capacity) ||
        !g_utf8_validate(n ? s : "",n,NULL)) return 0;
    PangoLayout *line = layout(NULL,s,n,size,weight,NULL);
    if (!line) return 0;
    gboolean ok = pango_layout_get_line_count(line) == 1;
    for (size_t i = 0; ok && i < count; ++i) {
        PangoRectangle bar;
        pango_layout_get_cursor_pos(line,(int)offsets[i],&bar,NULL);
        positions[i] = bar.x / (float)PANGO_SCALE;
    }
    g_object_unref(line);
    return ok;
}

static void paint_text(uint64_t id, float x, float y, float w, float h, const char *s, size_t n,
                       uint64_t a, uint64_t b, float size, uint32_t c, unsigned weight) {
    cairo_t *cr = context(id);
    if (!cr) return;
    PangoLayout *l = layout(cr, s, n, size, weight, NULL);
    if (!l) return;
    int height;
    pango_layout_get_size(l, NULL, &height);
    double top = y + (h - height / (double)PANGO_SCALE) / 2.0;
    sui_render_clip(id, x, y, w, h);
    color(cr, c);
    if (a == UINT64_MAX) {
        show_label(cr,l,x,y,h,height);
    } else if (a == b && b <= n) {
        SuiCaret bar = insertion_bar(l,(int)a,h,height);
        cairo_rectangle(cr,x+bar.x,y+bar.y,1,bar.height);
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
static void provide_text(GtkClipboard *cb, GtkSelectionData *data, guint info, gpointer value) {
    gtk_selection_data_set_text(data, value, -1);
}
static void release_text(GtkClipboard *cb, gpointer value) { g_free(value); }

// gtk_clipboard_set_text discards the ownership result. Only acknowledge a
// cut after GTK accepts the offer. GTK retains its own copy until clear.
static gboolean offer_text(GtkClipboard *cb, const char *s, size_t n) {
    if (n > INT_MAX || (n && (!s || !g_utf8_validate(s, (gssize)n, NULL)))) return FALSE;
    GtkTargetList *list = gtk_target_list_new(NULL, 0);
    gtk_target_list_add_text_targets(list, 0);
    gint count;
    GtkTargetEntry *targets = gtk_target_table_new_from_list(list, &count);
    gtk_target_list_unref(list);
    char *copy = g_strndup(n ? s : "", n);
    gboolean accepted = gtk_clipboard_set_with_data(cb, targets, count, provide_text, release_text, copy);
    gtk_target_table_free(targets, count);
    if (!accepted) g_free(copy);
    return accepted;
}
uint32_t sui_clipboard_write(uint64_t id, const char *s, size_t n) {
    if (!lookup(id)) return 0;
    GtkClipboard *cb = gtk_clipboard_get(GDK_SELECTION_CLIPBOARD);
    if (!offer_text(cb, s, n)) return 0;
    gtk_clipboard_set_can_store(cb, NULL, 0);
    return 1;
}
// Each info index selects one owned GBytes. GTK can request any format
// after the BLOOD buffers have gone out of scope, until release_formats.
static void provide_format(GtkClipboard *cb, GtkSelectionData *data, guint info, gpointer user) {
    GPtrArray *forms = user;
    if (info >= forms->len) return;
    gsize n;
    const guchar *bytes = g_bytes_get_data(g_ptr_array_index(forms, info), &n);
    gtk_selection_data_set(data, gtk_selection_data_get_target(data), 8, bytes, (gint)n);
}
static void release_formats(GtkClipboard *cb, gpointer user) { g_ptr_array_unref(user); }

static gboolean offer_formats(GtkClipboard *cb, const uint64_t *lens, size_t count,
                              const guchar *buf, size_t len, uint64_t plain) {
    if (!lens || !buf || !count || count % 2 || count / 2 > INT_MAX - 3) return FALSE;
    GPtrArray *forms = g_ptr_array_new_with_free_func((GDestroyNotify)g_bytes_unref);
    GtkTargetList *list = gtk_target_list_new(NULL, 0);
    gboolean accepted = FALSE;
    for (size_t i = 0; i < count; i += 2) {
        uint64_t name = lens[i], bytes = lens[i+1];
        if (!name || name > 255 || name > len || bytes > len-name || bytes > 32u*1024*1024) goto done;
        for (size_t j = 0; j < name; ++j) if (buf[j] < 33 || buf[j] > 126) goto done;
        char *target = g_strndup((const char *)buf, name);
        gtk_target_list_add(list, gdk_atom_intern(target, FALSE), 0, forms->len);
        g_free(target);
        g_ptr_array_add(forms, g_bytes_new(buf+name, bytes));
        buf += name + bytes;
        len -= name + bytes;
    }
    if (len) goto done;
    if (plain < forms->len) {
        // Preserve explicitly offered X11 atoms over the plain fallback.
        const char *aliases[] = {"UTF8_STRING", "STRING", "TEXT"};
        for (unsigned i = 0; i < G_N_ELEMENTS(aliases); ++i) {
            GdkAtom atom = gdk_atom_intern_static_string(aliases[i]);
            if (!gtk_target_list_find(list, atom, NULL)) gtk_target_list_add(list, atom, 0, (guint)plain);
        }
    }
    gint n;
    GtkTargetEntry *targets = gtk_target_table_new_from_list(list, &n);
    accepted = gtk_clipboard_set_with_data(cb, targets, n, provide_format, release_formats, forms);
    gtk_target_table_free(targets, n);
done:
    gtk_target_list_unref(list);
    if (!accepted) g_ptr_array_unref(forms);
    return accepted;
}

uint32_t sui_clipboard_write_formats(uint64_t id, const uint64_t *lens, size_t count,
                                     const guchar *buf, size_t len, uint64_t plain) {
    if (!lookup(id)) return 0;
    GtkClipboard *cb = gtk_clipboard_get(GDK_SELECTION_CLIPBOARD);
    if (!offer_formats(cb, lens, count, buf, len, plain)) return 0;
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
typedef struct { AtkObject parent; SemanticEntry data; uint64_t id; gint index; } SuiNode;
typedef AtkObjectClass SuiNodeClass;
typedef struct { GtkWidgetAccessible parent; GPtrArray *children; } SuiAccessible;
typedef GtkWidgetAccessibleClass SuiAccessibleClass;
typedef GtkDrawingArea SuiArea;
typedef GtkDrawingAreaClass SuiAreaClass;

static gboolean can_adjust(SuiNode *n) {
    return n->id && ATK_IS_VALUE(n) && !(n->data.state & (2 | 256 | SUI_OFFSCREEN));
}
typedef struct { uint64_t revision; int32_t id; char name[]; } SuiCustomAction;
static gint standard_actions(SuiNode *n) {
    if (can_adjust(n)) return 2;
    return n->id && sui_actionable(&n->data);
}
static GPtrArray *custom_actions(SuiNode *n) {
    if (!n->id || (n->data.state & (2 | 256 | SUI_OFFSCREEN))) return NULL;
    return g_object_get_data(G_OBJECT(n), "sui-custom-actions");
}
static gint actions(AtkAction *action) {
    SuiNode *n = (SuiNode *)action;
    if (!lookup(n->id)) return 0;
    GPtrArray *extra = custom_actions(n);
    return standard_actions(n) + (extra ? (gint)extra->len : 0);
}
static SuiCustomAction *custom_at(SuiNode *n, gint i) {
    i -= standard_actions(n);
    if (i < 0) return NULL;
    GPtrArray *extra = custom_actions(n);
    return extra && (guint)i < extra->len ? g_ptr_array_index(extra, i) : NULL;
}
static const gchar *action_name(AtkAction *action, gint i) {
    if (i < 0 || i >= actions(action)) return NULL;
    SuiCustomAction *extra = custom_at((SuiNode *)action, i);
    if (extra) return extra->name;
    if (ATK_IS_VALUE(action)) return i ? "decrement" : "increment";
    return "click";
}
static gboolean activate(AtkAction *action, gint i) {
    SuiNode *node = (SuiNode *)action;
    Window *w = lookup(node->id);
    if (!w || i < 0 || i >= actions(action)) return FALSE;
    SuiCustomAction *extra = custom_at(node, i);
    if (extra) {
        char request[80];
        g_snprintf(request, sizeof request, "{\"revision\":%" G_GUINT64_FORMAT ",\"id\":%d}",
                   (guint64)extra->revision, extra->id);
        emit(w, CUSTOM_ACTION, node->data.key, 0, 0, 0, 0, request);
        return TRUE;
    }
    if (can_adjust(node)) {
        emit(w, ADJUST_RANGE, node->data.key, 0, 0, i ? -1 : 1, 0, NULL);
        return TRUE;
    }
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
    if (!w) {
        if (x) *x = -1;
        if (y) *y = -1;
        if (width) *width = -1;
        if (height) *height = -1;
        return;
    }
    if (coord == ATK_XY_SCREEN && gtk_widget_get_window(w->area))
        gdk_window_get_origin(gtk_widget_get_window(w->area), &ox, &oy);
    if (x) *x = ox + node->data.x;
    if (y) *y = oy + node->data.y;
    if (width) *width = node->data.width;
    if (height) *height = node->data.height;
}
static gboolean can_focus(const SemanticEntry *item) {
    if (item->state & SUI_OFFSCREEN) return FALSE;
    return sui_actionable(item) || (!(item->state & 2) &&
        (item->role == SUI_EDITOR || item->role == SUI_SLIDER || item->role == SUI_SPIN_BUTTON ||
         item->role == SUI_TABLE || item->role == SUI_TREE ||
         (item->role == SUI_LIST && !(item->state & 16))));
}
static gboolean grab_target(AtkComponent *component) {
    SuiNode *node = (SuiNode *)component;
    Window *w = lookup(node->id);
    if (!w || !can_focus(&node->data)) return FALSE;
    gtk_widget_grab_focus(w->area);
    if (!node->id || !lookup(node->id)) return FALSE;
    emit(w, FOCUS_IN, node->data.key, 0, 0, 0, 0, NULL);
    return TRUE;
}
static void component_init(AtkComponentIface *iface) {
    iface->get_extents = extents;
    iface->grab_focus = grab_target;
}
G_DEFINE_TYPE_WITH_CODE(SuiNode, sui_node, ATK_TYPE_OBJECT,
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_ACTION, action_init)
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_COMPONENT, component_init))
G_DEFINE_TYPE(SuiAccessible, sui_accessible, GTK_TYPE_WIDGET_ACCESSIBLE)
G_DEFINE_TYPE(SuiArea, sui_area, GTK_TYPE_DRAWING_AREA)
// State queries and notifications must agree when a keyed child changes role.
static void node_states(const SemanticEntry *entry, guint8 *set) {
    uint32_t bits = entry->state;
    set[ATK_STATE_ENABLED] = set[ATK_STATE_SENSITIVE] = !(bits & 2);
    set[ATK_STATE_FOCUSED] = !!(bits & 1);
    set[ATK_STATE_BUSY] = !!(bits & SUI_BUSY);
    set[ATK_STATE_CHECKABLE] = entry->role == SUI_CHECKBOX || entry->role == SUI_RADIO ||
        entry->role == SUI_CHECK_MENU_ITEM || entry->role == SUI_RADIO_MENU_ITEM;
    set[ATK_STATE_CHECKED] = !!(bits & 4);
    set[ATK_STATE_INDETERMINATE] = !!(bits & 64) ||
        (entry->role == SUI_PROGRESS_BAR && (bits & SUI_INDETERMINATE));
    set[ATK_STATE_SELECTED] = !!(bits & 8);
    set[ATK_STATE_EXPANDABLE] = !!(bits & 48);
    set[ATK_STATE_EXPANDED] = !!(bits & 16);
    set[ATK_STATE_SELECTABLE] = sui_selectable(entry);
    if (entry->role == SUI_EDITOR) {
        set[ATK_STATE_SELECTABLE_TEXT] = !(bits & SUI_MASKED);
        set[bits & 128 ? ATK_STATE_MULTI_LINE : ATK_STATE_SINGLE_LINE] = 1;
    }
    if (entry->role == SUI_EDITOR || entry->role == SUI_SPIN_BUTTON)
        set[ATK_STATE_EDITABLE] = !(bits & (2 | 256));
    set[ATK_STATE_READ_ONLY] = !!(bits & 256);
    set[ATK_STATE_MULTISELECTABLE] = !!(bits & 512);
    set[ATK_STATE_SHOWING] = !(bits & SUI_OFFSCREEN);
    set[ATK_STATE_FOCUSABLE] = can_focus(entry);
}
static AtkStateSet *states(AtkObject *obj) {
    SuiNode *node = (SuiNode *)obj;
    AtkStateSet *s = atk_state_set_new();
    if (!node->id) { atk_state_set_add_state(s, ATK_STATE_DEFUNCT); return s; }
    atk_state_set_add_state(s, ATK_STATE_VISIBLE);
    guint8 current[ATK_STATE_LAST_DEFINED] = {0};
    node_states(&node->data, current);
    for (int i = 0; i < ATK_STATE_LAST_DEFINED; ++i)
        if (current[i]) atk_state_set_add_state(s, i);
    return s;
}
static gint node_index(AtkObject *obj) { return ((SuiNode *)obj)->index; }
static void sui_node_class_init(SuiNodeClass *klass) {
    (void)sui_node_parent_class;
    klass->ref_state_set = states;
    klass->get_index_in_parent = node_index;
}
static void sui_node_init(SuiNode *node) { node->index = -1; }

// Ranges follow the order of their keyed entries. Copy their numeric data
// into the ATK child before returning. The caller owns both input slices.
typedef struct { uint64_t key; float current, min, max, step; } SemanticRange;
_Static_assert(sizeof(SemanticRange) == 24, "SemanticRange ABI");
typedef struct { SuiNode parent; SemanticRange range; } SuiSlider;
typedef SuiNodeClass SuiSliderClass;
static void slider_value(AtkValue *obj, gdouble *value, gchar **text) {
    SuiSlider *s = (SuiSlider *)obj;
    if (value) *value = s->parent.id ? s->range.current : NAN;
    if (text) *text = s->parent.id ? g_strdup(atk_object_get_description(ATK_OBJECT(obj))) : NULL;
}
static AtkRange *slider_range(AtkValue *obj) {
    SuiSlider *s = (SuiSlider *)obj;
    return s->parent.id ? atk_range_new(s->range.min, s->range.max, NULL) : NULL;
}
static gdouble slider_increment(AtkValue *obj) {
    SuiSlider *s = (SuiSlider *)obj;
    return s->parent.id ? s->range.step : 0;
}
static gboolean request_slider_value(AtkValue *obj, gdouble value) {
    SuiNode *n = (SuiNode *)obj;
    Window *w = lookup(n->id);
    if (!w || !can_adjust(n) || !isfinite(value)) return FALSE;
    emit(w, ADJUST_RANGE, n->data.key, CLAMP(value,-G_MAXFLOAT,G_MAXFLOAT), 0, 0, 0, NULL);
    return TRUE;
}
static void slider_set(AtkValue *obj, gdouble value) { request_slider_value(obj, value); }
static void slider_number(GValue *out, gdouble v) {
    g_value_init(out, G_TYPE_DOUBLE);
    g_value_set_double(out, v);
}
static void slider_current(AtkValue *obj, GValue *v) {
    gdouble n;
    slider_value(obj, &n, NULL);
    slider_number(v, n);
}
static void slider_min(AtkValue *obj, GValue *v) { slider_number(v, ((SuiSlider *)obj)->range.min); }
static void slider_max(AtkValue *obj, GValue *v) { slider_number(v, ((SuiSlider *)obj)->range.max); }
static void slider_step(AtkValue *obj, GValue *v) { slider_number(v, slider_increment(obj)); }
static gboolean slider_set_current(AtkValue *obj, const GValue *v) {
    return G_VALUE_HOLDS_DOUBLE(v) && request_slider_value(obj, g_value_get_double(v));
}
static void slider_value_init(AtkValueIface *iface) {
    iface->get_value_and_text = slider_value;
    iface->get_range = slider_range;
    iface->get_increment = slider_increment;
    iface->set_value = slider_set;
    iface->get_current_value = slider_current;
    iface->get_minimum_value = slider_min;
    iface->get_maximum_value = slider_max;
    iface->get_minimum_increment = slider_step;
    iface->set_current_value = slider_set_current;
}
G_DEFINE_TYPE_WITH_CODE(SuiSlider, sui_slider, sui_node_get_type(),
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_VALUE, slider_value_init))
static void sui_slider_init(SuiSlider *s) { (void)s; }
static void sui_slider_class_init(SuiSliderClass *klass) { (void)klass; }

// Only ordinary editors implement AtkText. ATK offsets count Unicode scalars.
// The description is already the owned, committed value from the current tree.
typedef struct { SuiNode parent; gint length, anchor, caret; guint64 revision; } SuiEditor;
typedef SuiNodeClass SuiEditorClass;
static const char *editor_text(AtkText *text) {
    const char *s = ((SuiNode *)text)->id ? atk_object_get_description(ATK_OBJECT(text)) : NULL;
    return s ? s : "";
}
static gint editor_length(AtkText *text) {
    return ((SuiNode *)text)->id ? ((SuiEditor *)text)->length : 0;
}
static gchar *editor_range(AtkText *text, gint start, gint end) {
    gint length = editor_length(text);
    if (end == -1 || end > length) end = length;
    if (start < 0 || start > end) return NULL;
    return g_utf8_substring(editor_text(text), start, end);
}
static gunichar editor_char(AtkText *text, gint offset) {
    if (offset < 0 || offset >= editor_length(text)) return 0;
    return g_utf8_get_char(g_utf8_offset_to_pointer(editor_text(text), offset));
}
static gboolean editor_boundary(PangoLogAttr a, AtkTextGranularity granularity) {
    if (granularity == ATK_TEXT_GRANULARITY_WORD) return a.is_word_start;
    if (granularity == ATK_TEXT_GRANULARITY_SENTENCE) return a.is_sentence_start;
    return a.is_mandatory_break;
}
static gchar *editor_segment(AtkText *text, gint offset, AtkTextGranularity granularity,
                             gint *start, gint *end) {
    gint length = editor_length(text);
    if (offset < 0 || offset >= length || granularity < ATK_TEXT_GRANULARITY_CHAR ||
        granularity > ATK_TEXT_GRANULARITY_PARAGRAPH) {
        if (start) *start = -1;
        if (end) *end = -1;
        return NULL;
    }
    gint a = offset, b = offset + 1;
    if (granularity != ATK_TEXT_GRANULARITY_CHAR) {
        // Request logical word, sentence and hard line boundaries on demand.
        PangoLogAttr *attrs = g_new0(PangoLogAttr, length + 1);
        pango_get_log_attrs(editor_text(text), -1, -1, pango_language_get_default(), attrs, length + 1);
        while (a && !editor_boundary(attrs[a], granularity)) --a;
        while (b < length && !editor_boundary(attrs[b], granularity)) ++b;
        g_free(attrs);
    }
    if (start) *start = a;
    if (end) *end = b;
    return editor_range(text, a, b);
}
static gint editor_caret(AtkText *text) {
    SuiEditor *e = (SuiEditor *)text;
    return e->parent.id && e->revision ? e->caret : -1;
}
static gint editor_selections(AtkText *text) {
    SuiEditor *e = (SuiEditor *)text;
    return editor_caret(text) >= 0 && e->anchor != e->caret;
}
static gchar *editor_selection(AtkText *text, gint index, gint *start, gint *end) {
    if (index || !editor_selections(text)) return NULL;
    SuiEditor *e = (SuiEditor *)text;
    gint a = MIN(e->anchor,e->caret), b = MAX(e->anchor,e->caret);
    if (start) *start = a;
    if (end) *end = b;
    return editor_range(text,a,b);
}
// Queue a request against the published revision. Only the app can change
// the selection. A late request is checked against the focused document.
static gboolean editor_request(AtkText *text, gint anchor, gint caret) {
    SuiEditor *e = (SuiEditor *)text;
    Window *w = lookup(e->parent.id);
    if (!w || !e->revision || anchor < 0 || anchor > e->length || caret < 0 || caret > e->length) return FALSE;
    const char *s = editor_text(text);
    char request[64];
    g_snprintf(request,sizeof request,"[%" G_GUINT64_FORMAT ",%d,%d]", e->revision,
               (int)(g_utf8_offset_to_pointer(s,anchor) - s), (int)(g_utf8_offset_to_pointer(s,caret) - s));
    emit(w, SELECT_TEXT, e->parent.data.key, 0, 0, 0, 0, request);
    return TRUE;
}
static gboolean editor_set_caret(AtkText *text, gint caret) { return editor_request(text, caret, caret); }
static gboolean editor_add_selection(AtkText *text, gint a, gint b) {
    return editor_request(text,a,b == -1 ? editor_length(text) : b);
}
static gboolean editor_set_selection(AtkText *text, gint index, gint a, gint b) {
    return !index && editor_add_selection(text,a,b);
}
static gboolean editor_remove_selection(AtkText *text, gint index) {
    return !index && editor_set_caret(text,editor_caret(text));
}
static void editor_iface(AtkTextIface *iface) {
    iface->get_character_count = editor_length;
    iface->get_character_at_offset = editor_char;
    iface->get_text = editor_range;
    iface->get_string_at_offset = editor_segment;
    iface->get_caret_offset = editor_caret;
    iface->get_n_selections = editor_selections;
    iface->get_selection = editor_selection;
    iface->set_caret_offset = editor_set_caret;
    iface->add_selection = editor_add_selection;
    iface->set_selection = editor_set_selection;
    iface->remove_selection = editor_remove_selection;
}
G_DEFINE_TYPE_WITH_CODE(SuiEditor, sui_editor, sui_node_get_type(),
                        G_IMPLEMENT_INTERFACE(ATK_TYPE_TEXT, editor_iface))
static void sui_editor_class_init(SuiEditorClass *klass) { (void)klass; }
static void sui_editor_init(SuiEditor *editor) { editor->caret = editor->anchor = -1; }

static void editor_update(AtkObject *obj, const char *value, gboolean fresh) {
    SuiEditor *editor = (SuiEditor *)obj;
    const char *old = editor_text(ATK_TEXT(obj));
    if (!fresh && !strcmp(old, value)) return;
    const char *a = old, *b = value, *old_end = old + strlen(old), *new_end = value + strlen(value);
    gint start = 0;
    while (*a && *b && g_utf8_get_char(a) == g_utf8_get_char(b)) {
        a = g_utf8_next_char(a);
        b = g_utf8_next_char(b);
        ++start;
    }
    while (old_end > a && new_end > b &&
           g_utf8_get_char(g_utf8_prev_char(old_end)) == g_utf8_get_char(g_utf8_prev_char(new_end))) {
        old_end = g_utf8_prev_char(old_end);
        new_end = g_utf8_prev_char(new_end);
    }
    if (!fresh && a != old_end) {
        gchar *removed = g_strndup(a, old_end - a);
        g_signal_emit_by_name(obj, "text-remove", start, (gint)g_utf8_strlen(removed, -1), removed);
        g_free(removed);
    }
    editor->length = (gint)g_utf8_strlen(value, -1);
    atk_object_set_description(obj, value);
    if (!fresh && b != new_end) {
        gchar *added = g_strndup(b, new_end - b);
        g_signal_emit_by_name(obj, "text-insert", start, (gint)g_utf8_strlen(added, -1), added);
        g_free(added);
    }
}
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
    if (node->data.role == SUI_EDITOR) atk_object_set_description(ATK_OBJECT(node), "");
    atk_object_set_parent(ATK_OBJECT(node), NULL);
    g_signal_emit_by_name(root, "children-changed::remove", i, node);
    atk_object_notify_state_change(ATK_OBJECT(node), ATK_STATE_DEFUNCT, TRUE);
    g_object_unref(node);
}
#if ATK_CHECK_VERSION(2,46,0)
// Compare by key before positional child reuse. Moving an existing toast must
// not re-announce its text, even when a sibling was inserted ahead of it.
static guint8 *live_changes(SuiAccessible *root, const SemanticEntry *items, size_t count, const char *p) {
    guint8 *changed = NULL;
    for (size_t i = 0; i < count; ++i) {
        const char *label = p;
        const char *detail = label + strlen(label) + 1;
        p = detail + strlen(detail) + 1;
        if (!sui_live(&items[i])) continue;
        SuiNode *prior = NULL;
        for (guint j = 0; j < root->children->len; ++j) {
            SuiNode *node = g_ptr_array_index(root->children, j);
            if (node->data.key == items[i].key) { prior = node; break; }
        }
        if (prior && prior->data.role == items[i].role &&
                !g_strcmp0(atk_object_get_name(ATK_OBJECT(prior)), label) &&
                !g_strcmp0(atk_object_get_description(ATK_OBJECT(prior)), detail)) continue;
        if (!changed) changed = g_new0(guint8, count);
        changed[i] = 1;
    }
    return changed;
}
#endif
static void release_custom_actions(gpointer actions) {
    g_ptr_array_unref(actions);
}
// Action keys follow publication order, with one NUL-terminated UTF-8 name per id.
// Borrow all inputs for this call only. Reject invalid batches before changing live nodes.
uint32_t sui_accessibility_publish_actions(uint64_t id, const SemanticEntry *items, size_t count,
        const char *strings, size_t n, uint64_t key, uint64_t anchor, uint64_t caret, uint64_t revision,
        const SemanticRange *ranges, size_t range_count, const uint64_t *keys, size_t action_count,
        const int32_t *ids, size_t id_count, const char *names, size_t name_bytes) {
    Window *w = lookup(id);
    if (!w || count > INT_MAX || (count && (!strings || !items)) ||
        range_count > count || (range_count && !ranges)) return 0;
    if (action_count != id_count || action_count > INT_MAX - 2 ||
        (action_count && (!keys || !ids || !names))) return 0;
    size_t ai = 0, pos = 0;
    for (size_t i = 0; i < count && ai < action_count; ++i) {
        while (ai < action_count && keys[ai] == items[i].key) {
            if (pos >= name_bytes) return 0;
            const char *end = memchr(names + pos, 0, name_bytes - pos);
            if (!end || !g_utf8_validate(names + pos, end - (names + pos), NULL)) return 0;
            pos = end - names + 1;
            ++ai;
        }
    }
    if (ai != action_count || pos != name_bytes) return 0;
    ai = 0;
    size_t ri = 0;
    for (size_t i = 0; i < count && ri < range_count; ++i) {
        const SemanticRange *r = &ranges[ri];
        if (r->key != items[i].key) continue;
        if (items[i].role != SUI_SLIDER || !isfinite(r->min) || !isfinite(r->max) ||
            r->min >= r->max || !isfinite(r->step) || r->step <= 0 ||
            r->current < r->min || r->current > r->max) return 0;
        ++ri;
    }
    if (ri != range_count) return 0;
    ri = 0;
    size_t off = 0;
    gboolean masked = FALSE;
    for (size_t i = 0; i < 2 * count; i++) {
        if (off >= n) return 0;
        const char *end = memchr(strings + off, 0, n - off);
        if (!end) return 0;
        if ((i & 1) && !sui_valid_value(&items[i / 2],end - (strings + off))) return 0;
        if ((i & 1) && items[i / 2].role == SUI_EDITOR) {
            if ((items[i / 2].state & (SUI_MASKED | 1)) == (SUI_MASKED | 1)) masked = TRUE;
            const char *s = strings + off;
            size_t bytes = (size_t)(end - s);
            if (bytes >= G_MAXINT || !g_utf8_validate(s, bytes, NULL)) return 0;
            if (revision && items[i / 2].key == key && (anchor > bytes || caret > bytes ||
                (s[anchor] & 0xc0) == 0x80 || (s[caret] & 0xc0) == 0x80)) return 0;
        }
        off = end - strings + 1;
    }
    if (off != n) return 0;
    set_masked(w,masked);
    SuiAccessible *root = (SuiAccessible *)gtk_widget_get_accessible(w->area);
    static const AtkRole roles[] = { ATK_ROLE_UNKNOWN, ATK_ROLE_PUSH_BUTTON, ATK_ROLE_LABEL,
        ATK_ROLE_ENTRY, ATK_ROLE_CHECK_BOX, ATK_ROLE_LIST, ATK_ROLE_LIST_ITEM, ATK_ROLE_LINK,
        ATK_ROLE_SLIDER, ATK_ROLE_WINDOW, ATK_ROLE_GROUPING, ATK_ROLE_RADIO_BUTTON, ATK_ROLE_MENU,
        ATK_ROLE_MENU_ITEM, ATK_ROLE_CHECK_MENU_ITEM, ATK_ROLE_COMBO_BOX, ATK_ROLE_MENU_BAR, ATK_ROLE_RADIO_MENU_ITEM,
        ATK_ROLE_TABLE, ATK_ROLE_TABLE_ROW, ATK_ROLE_TABLE_COLUMN_HEADER, ATK_ROLE_TREE, ATK_ROLE_TREE_ITEM,
        ATK_ROLE_TABLE, ATK_ROLE_TABLE_CELL, ATK_ROLE_SPIN_BUTTON, ATK_ROLE_GROUPING, ATK_ROLE_TABLE_CELL,
        ATK_ROLE_DIALOG, ATK_ROLE_ALERT,
#if ATK_CHECK_VERSION(2,56,0)
        ATK_ROLE_SWITCH,
#else
        ATK_ROLE_TOGGLE_BUTTON,
#endif
        ATK_ROLE_PAGE_TAB, ATK_ROLE_PAGE_TAB_LIST, ATK_ROLE_PANEL,
        ATK_ROLE_STATUSBAR, ATK_ROLE_ALERT, ATK_ROLE_LANDMARK, ATK_ROLE_TOOL_BAR, ATK_ROLE_PROGRESS_BAR,
        ATK_ROLE_COMMENT, ATK_ROLE_DESCRIPTION_LIST, ATK_ROLE_DESCRIPTION_TERM, ATK_ROLE_DESCRIPTION_VALUE
    };
    _Static_assert(G_N_ELEMENTS(roles) == SUI_DEFINITION + 1, "Missing ATK role");
#if ATK_CHECK_VERSION(2,46,0)
    guint8 *changed = live_changes(root, items, count, strings);
#endif
    while (root->children->len > count) remove_child(root, root->children->len - 1);
    const char *p = strings;
    for (size_t i = 0; i < count; i++) {
        SuiNode *node = i < root->children->len ? g_ptr_array_index(root->children, i) : NULL;
        gboolean hidden = (items[i].state & SUI_MASKED) != 0;
        gboolean editor = items[i].role == SUI_EDITOR && !hidden;
        gboolean slider = ri < range_count && ranges[ri].key == items[i].key;
        if (node && (node->data.key != items[i].key || ATK_IS_TEXT(node) != editor || ATK_IS_VALUE(node) != slider ||
                     ((node->data.state ^ items[i].state) & SUI_MASKED))) {
            remove_child(root, i);
            node = NULL;
        }
        gboolean fresh = !node;
        if (fresh) {
            node = g_object_new(editor ? sui_editor_get_type() : slider ? sui_slider_get_type() : sui_node_get_type(), NULL);
            atk_object_initialize(ATK_OBJECT(node), NULL);
            node->id = id;
            node->index = (int)i;
            atk_object_set_parent(ATK_OBJECT(node), ATK_OBJECT(root));
            g_ptr_array_insert(root->children, (int)i, node);
        }
        AtkObject *a = ATK_OBJECT(node);
        SemanticEntry previous = node->data;
        node->data = items[i];
        GPtrArray *extra = NULL;
        while (ai < action_count && keys[ai] == items[i].key) {
            if (!extra) extra = g_ptr_array_new_with_free_func(g_free);
            size_t len = strlen(names) + 1;
            SuiCustomAction *copy = g_malloc(sizeof *copy + len);
            copy->revision = revision;
            copy->id = ids[ai++];
            memcpy(copy->name, names, len);
            names += len;
            g_ptr_array_add(extra, copy);
        }
        if (extra || (!fresh && g_object_get_data(G_OBJECT(node), "sui-custom-actions")))
            g_object_set_data_full(G_OBJECT(node), "sui-custom-actions", extra, release_custom_actions);
        gboolean range_changed = FALSE;
        if (slider) {
            SuiSlider *s = (SuiSlider *)node;
            range_changed = !fresh && memcmp(&s->range, ranges + ri, sizeof s->range) != 0;
            s->range = ranges[ri++];
        }
        atk_object_set_role(a, hidden ? ATK_ROLE_PASSWORD_TEXT :
            roles[items[i].role < G_N_ELEMENTS(roles) ? items[i].role : 0]);
        atk_object_set_name(a, p);
        p += strlen(p) + 1;
        if (editor) {
            SuiEditor *e = (SuiEditor *)node;
            gint before = e->caret, prior = e->anchor;
            e->revision = 0;
            editor_update(a, p, fresh);
            if (revision && key == node->data.key && (node->data.state & (1 | 2 | SUI_OFFSCREEN)) == 1) {
                e->anchor = (gint)g_utf8_pointer_to_offset(p, p + anchor);
                e->caret = (gint)g_utf8_pointer_to_offset(p, p + caret);
                e->revision = revision;
            } else e->anchor = e->caret = -1;
            if (!fresh && before != e->caret && e->caret >= 0)
                g_signal_emit_by_name(a, "text-caret-moved", e->caret);
            if (!fresh && (prior != before || e->anchor != e->caret) && (prior != e->anchor || before != e->caret))
                g_signal_emit_by_name(a, "text-selection-changed");
        } else {
            const char *old = atk_object_get_description(a);
            gboolean text_changed = slider && !fresh && g_strcmp0(old, p);
            atk_object_set_description(a, p);
            if (range_changed || text_changed)
                g_signal_emit_by_name(a, "value-changed", (double)((SuiSlider *)node)->range.current, p);
        }
        p += strlen(p) + 1;
        if (fresh) g_signal_emit_by_name(root, "children-changed::add", (unsigned)i, a);
        if (!fresh && (previous.x != node->data.x || previous.y != node->data.y ||
                       previous.width != node->data.width || previous.height != node->data.height)) {
            AtkRectangle bounds;
            extents(ATK_COMPONENT(a), &bounds.x, &bounds.y, &bounds.width, &bounds.height, ATK_XY_WINDOW);
            g_signal_emit_by_name(a, "bounds-changed", &bounds);
        }
        if (!fresh && (previous.state != items[i].state || previous.role != items[i].role)) {
            guint8 before[ATK_STATE_LAST_DEFINED] = {0}, after[ATK_STATE_LAST_DEFINED] = {0};
            node_states(&previous, before);
            node_states(&items[i], after);
            for (int j = 0; j < ATK_STATE_LAST_DEFINED; ++j)
                if (before[j] != after[j]) atk_object_notify_state_change(a, j, after[j]);
        }
    }
#if ATK_CHECK_VERSION(2,46,0)
    for (size_t i = 0; changed && i < count; ++i) {
        if (!changed[i]) continue;
        AtkObject *node = ATK_OBJECT(g_ptr_array_index(root->children, i));
        const char *label = atk_object_get_name(node), *detail = atk_object_get_description(node);
        gchar *message = g_strconcat(label, detail && *detail ? ". " : "", detail, NULL);
#if ATK_CHECK_VERSION(2,50,0)
        g_signal_emit_by_name(root, "notification", message, items[i].role == SUI_ALERT ? ATK_LIVE_ASSERTIVE : ATK_LIVE_POLITE);
#else
        g_signal_emit_by_name(root, "announcement", message);
#endif
        g_free(message);
    }
    g_free(changed);
#endif
    return 1;
}

uint32_t sui_accessibility_publish_ranges(uint64_t id, const SemanticEntry *items, size_t count,
        const char *strings, size_t n, uint64_t key, uint64_t anchor, uint64_t caret, uint64_t revision,
        const SemanticRange *ranges, size_t range_count) {
    return sui_accessibility_publish_actions(id,items,count,strings,n,key,anchor,caret,revision,
        ranges,range_count,NULL,0,NULL,0,NULL,0);
}

uint32_t sui_accessibility_publish_editor(uint64_t id, const SemanticEntry *items, size_t count,
        const char *strings, size_t n, uint64_t key, uint64_t anchor, uint64_t caret, uint64_t revision) {
    return sui_accessibility_publish_ranges(id,items,count,strings,n,key,anchor,caret,revision,NULL,0);
}

uint32_t sui_accessibility_publish(uint64_t id, const SemanticEntry *items, size_t count,
                                   const char *strings, size_t n) {
    return sui_accessibility_publish_editor(id,items,count,strings,n,0,0,0,0);
}
