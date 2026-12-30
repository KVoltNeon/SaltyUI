#include "path_stream.h"
#include <sys/stat.h>

// Per-window decoded pixels. The table owns each path and entry, including
// its recency link, so replacement, eviction and closing share one teardown.
enum { picture_budget = 96 * 1024 * 1024, picture_limit = 1024 };
typedef struct {
    Window *owner;
    GList link;
    GdkPixbuf *image;
    gsize bytes;
    struct stat file;
} Picture;

static void drop_picture(gpointer data) {
    Picture *entry = data;
    g_queue_unlink(&entry->owner->recent_pictures, &entry->link);
    entry->owner->picture_bytes -= entry->bytes;
    g_object_unref(entry->image);
    g_free(entry);
}

static GdkPixbuf *load_picture(Window *win, const char *path) {
    if (!win->pictures)
        win->pictures = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, drop_picture);
    struct stat file;
    if (stat(path, &file) || !S_ISREG(file.st_mode)) {
        g_hash_table_remove(win->pictures, path);
        return NULL;
    }
    Picture *entry = g_hash_table_lookup(win->pictures, path);
    if (entry) {
        const struct stat *old = &entry->file;
        if (file.st_dev == old->st_dev && file.st_ino == old->st_ino && file.st_size == old->st_size &&
            file.st_mtim.tv_sec == old->st_mtim.tv_sec && file.st_mtim.tv_nsec == old->st_mtim.tv_nsec &&
            file.st_ctim.tv_sec == old->st_ctim.tv_sec && file.st_ctim.tv_nsec == old->st_ctim.tv_nsec) {
            g_queue_unlink(&win->recent_pictures, &entry->link);
            g_queue_push_head_link(&win->recent_pictures, &entry->link);
            return entry->image;
        }
        g_hash_table_remove(win->pictures, path);
    }
    int w, h;
    if (!gdk_pixbuf_get_file_info(path, &w, &h) || w <= 0 || h <= 0 || (int64_t)w*h > 16777216)
        return NULL;
    GdkPixbuf *image = gdk_pixbuf_new_from_file(path, NULL);
    if (!image) return NULL;
    gsize bytes = (gsize)gdk_pixbuf_get_rowstride(image) * gdk_pixbuf_get_height(image);
    if (bytes > picture_budget) {
        g_object_unref(image);
        return NULL;
    }
    while (win->picture_bytes + bytes > picture_budget || win->recent_pictures.length >= picture_limit)
        g_hash_table_remove(win->pictures, g_queue_peek_tail(&win->recent_pictures));
    entry = g_new(Picture, 1);
    *entry = (Picture){.owner=win, .link.data=g_strdup(path), .image=image, .bytes=bytes, .file=file};
    win->picture_bytes += bytes;
    g_queue_push_head_link(&win->recent_pictures, &entry->link);
    g_hash_table_insert(win->pictures, entry->link.data, entry);
    return image;
}

static void add_color(cairo_pattern_t *pattern, double t, uint32_t c) {
    cairo_pattern_add_color_stop_rgba(pattern, t, (c >> 24)/255., ((c >> 16)&255)/255.,
                                      ((c >> 8)&255)/255., (c&255)/255.);
}

void sui_render_premium(uint64_t id, uint32_t kind, float x, float y, float w, float h,
                        const char *s, size_t n, uint32_t a, uint32_t b, float radius, float width) {
    cairo_t *cr = context(id);
    if (!cr || w <= 0 || h <= 0) return;
    if (kind == 11) {
        PangoLayout *line = layout(cr,s,n,radius,b,&width);
        if (!line) return;
        int height;
        pango_layout_get_size(line,NULL,&height);
        sui_render_clip(id,x,y,w,h);
        color(cr,a);
        show_label(cr,line,x,y,h,height);
        sui_render_unclip(id);
        g_object_unref(line);
        return;
    }
    if (kind == 12) { cairo_save(cr); cairo_push_group(cr); return; }
    if (kind == 13) {
        cairo_pop_group_to_source(cr);
        round_box(cr,x,y,w,h,radius);
        cairo_fill(cr);
        cairo_restore(cr);
        return;
    }
    if (kind == 9) {
        cairo_push_group(cr);
        cairo_translate(cr, x, y);
        cairo_scale(cr, w, w);
        cairo_translate(cr, -x, -y);
        return;
    }
    if (kind == 10) {
        cairo_pop_group_to_source(cr);
        cairo_paint_with_alpha(cr, width);
        return;
    }
    cairo_save(cr);
    int vector = kind == 7 || kind == 8;
    if (vector && (!s || a >= n)) { cairo_restore(cr); return; }
    if (kind == 4 || vector) {
        float p[6];
        size_t i = vector ? a : 0;
        while (i < n) {
            switch (next_segment(s, n, &i, p)) {
            case 'M': cairo_move_to(cr, p[0], p[1]); break;
            case 'L': cairo_line_to(cr, p[0], p[1]); break;
            case 'C': cairo_curve_to(cr, p[0], p[1], p[2], p[3], p[4], p[5]); break;
            case 'Z': cairo_close_path(cr); break;
            default: cairo_new_path(cr); cairo_restore(cr); return;
            }
        }
        cairo_set_fill_rule(cr, CAIRO_FILL_RULE_EVEN_ODD);
        cairo_set_line_join(cr, CAIRO_LINE_JOIN_ROUND);
        cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
    }
    if (kind == 4) {
        if (a & 255) { color(cr, a); cairo_fill_preserve(cr); }
        if ((b & 255) && width > 0) {
            color(cr, b);
            cairo_set_line_width(cr, width);
            cairo_stroke(cr);
        }
        cairo_new_path(cr);
    } else if (kind >= 5 && kind <= 8) {
        uint32_t type = vector ? kind - 2 : kind;
        SuiRamp ramp;
        if (!read_ramp(s, vector ? a : n, type, &ramp)) {
            cairo_new_path(cr);
            cairo_restore(cr);
            return;
        }
        const float *p = ramp.point;
        cairo_pattern_t *pat;
        if (type == 5) {
            pat = cairo_pattern_create_linear(p[0], p[1], p[2], p[3]);
        } else {
            // Transform only the pattern so the rounded outline and its
            // stroke keep their original proportions on eccentric ellipses.
            double sx = 1.0 / p[2], sy = 1.0 / p[3];
            pat = cairo_pattern_create_radial((p[4] - p[0])*sx, (p[5] - p[1])*sy, 0, 0, 0, 1);
            cairo_matrix_t m;
            cairo_matrix_init(&m, sx, 0, 0, sy, -p[0]*sx, -p[1]*sy);
            cairo_pattern_set_matrix(pat, &m);
        }
        for (size_t i = 0; i < ramp.count; ++i)
            add_color(pat, ramp.stops[i].position, ramp.stops[i].color);
        cairo_pattern_set_extend(pat, CAIRO_EXTEND_PAD);
        if (cairo_pattern_status(pat) == CAIRO_STATUS_SUCCESS) {
            cairo_set_source(cr, pat);
            if (!vector) round_box(cr, x, y, w, h, radius);
            if (width > 0) {
                cairo_set_line_width(cr, width);
                cairo_stroke(cr);
            } else cairo_fill(cr);
        }
        cairo_new_path(cr);
        cairo_pattern_destroy(pat);
    } else {
        round_box(cr, x, y, w, h, radius);
        cairo_clip(cr);
        if (kind == 14 && valid_pixels(s,n,a,b)) {
            cairo_surface_t *surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32,a,b);
            if (cairo_surface_status(surface) == CAIRO_STATUS_SUCCESS) {
                cairo_surface_flush(surface);
                unsigned char *data = cairo_image_surface_get_data(surface);
                int stride = cairo_image_surface_get_stride(surface);
                for (uint32_t row=0; row<b; ++row) memcpy(data+stride*row,s+4*a*row,a*4);
                cairo_surface_mark_dirty(surface);
                SuiImagePose p = image_pose(kind,a,b,width,w,h,a,b);
                cairo_translate(cr,x+p.x,y+p.y);
                cairo_scale(cr,p.scale,p.scale);
                cairo_set_source_surface(cr,surface,0,0);
                cairo_pattern_set_extend(cairo_get_source(cr),CAIRO_EXTEND_PAD);
                cairo_paint(cr);
            }
            cairo_surface_destroy(surface);
        } else if ((kind == 1 || kind == 15) && n && n < 32768 && !memchr(s, 0, n)) {
            gchar *path = g_strndup(s, n);
            GdkPixbuf *image = load_picture(lookup(id), path);
            g_free(path);
            if (image) {
                double iw = gdk_pixbuf_get_width(image), ih = gdk_pixbuf_get_height(image);
                SuiImagePose p = image_pose(kind,a,b,width,w,h,iw,ih);
                cairo_translate(cr, x+w*.5, y+h*.5);
                cairo_rotate(cr, p.angle);
                cairo_translate(cr, -x-w*.5, -y-h*.5);
                cairo_translate(cr, x+p.x, y+p.y);
                cairo_scale(cr, p.scale, p.scale);
                gdk_cairo_set_source_pixbuf(cr, image, 0, 0);
                cairo_pattern_set_extend(cairo_get_source(cr),CAIRO_EXTEND_PAD);
                cairo_paint(cr);
            }
        } else if (kind == 2 || kind == 3) {
            cairo_pattern_t *pat = cairo_pattern_create_linear(x, y, kind == 2 ? x+w : x, kind == 3 ? y+h : y);
            add_color(pat, 0, a);
            add_color(pat, 1, b);
            cairo_set_source(cr, pat);
            cairo_paint(cr);
            cairo_pattern_destroy(pat);
        }
    }
    cairo_restore(cr);
}
