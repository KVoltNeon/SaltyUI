#include "path_stream.h"
#include <sys/stat.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

// Per-window decoded pixels. The table owns each path and entry, including
// its recency link, so replacement, eviction and closing share one teardown.
enum { picture_encoded_limit = 256 * 1024 * 1024, picture_budget = 96 * 1024 * 1024, picture_limit = 1024 };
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

// Rune 4db55851 rune-image/src/limits.rs. Keep the existing smaller
// per-window allocation bound in addition to the source side limit.
static gboolean picture_dimensions_allowed(int w, int h) {
    return w > 0 && h > 0 && w <= 8192 && h <= 8192 && (int64_t)w*h <= 16777216;
}

static gboolean same_picture_file(const struct stat *file, const struct stat *old) {
    return file->st_dev == old->st_dev && file->st_ino == old->st_ino && file->st_size == old->st_size &&
        file->st_mtim.tv_sec == old->st_mtim.tv_sec && file->st_mtim.tv_nsec == old->st_mtim.tv_nsec &&
        file->st_ctim.tv_sec == old->st_ctim.tv_sec && file->st_ctim.tv_nsec == old->st_ctim.tv_nsec;
}

static void picture_size_prepared(GdkPixbufLoader *loader, int w, int h, gpointer data) {
    if (!picture_dimensions_allowed(w, h)) {
        *(gboolean *)data = FALSE;
        gdk_pixbuf_loader_set_size(loader, 1, 1);
    }
}

// Like Read::take(max_bytes + 1), read only one byte beyond the budget
// when a regular file grows after the initial metadata check.
static gsize picture_read_size(gsize total, gsize capacity) {
    if (total > picture_encoded_limit) return 0;
    return MIN(capacity, picture_encoded_limit - total + 1);
}

// Rune decode.rs read_regular_file_checked_max. On a miss, bind the size
// check and decode to one nonblocking descriptor. The loader borrows the
// validity flag until unref. Return one owned pixbuf only on success.
static GdkPixbuf *decode_picture(const char *path, const struct stat *expected) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NONBLOCK);
    if (fd < 0) return NULL;
    struct stat actual;
    if (fstat(fd, &actual) || !S_ISREG(actual.st_mode) || !same_picture_file(&actual, expected)) {
        close(fd);
        return NULL;
    }
    GdkPixbufLoader *loader = gdk_pixbuf_loader_new();
    gboolean valid = TRUE;
    g_signal_connect(loader, "size-prepared", G_CALLBACK(picture_size_prepared), &valid);
    guchar buffer[16384];
    gsize total = 0;
    while (valid) {
        ssize_t n = read(fd, buffer, picture_read_size(total, sizeof(buffer)));
        if (n < 0 && errno == EINTR) continue;
        if (n == 0) break;
        if (n < 0 || (gsize)n > picture_encoded_limit - total ||
            !gdk_pixbuf_loader_write(loader, buffer, (gsize)n, NULL)) {
            valid = FALSE;
            break;
        }
        total += (gsize)n;
    }
    if (!gdk_pixbuf_loader_close(loader, NULL) || fstat(fd, &actual) ||
        !same_picture_file(&actual, expected)) valid = FALSE;
    close(fd);
    GdkPixbuf *image = valid ? gdk_pixbuf_loader_get_pixbuf(loader) : NULL;
    if (image) g_object_ref(image);
    g_object_unref(loader);
    return image;
}

static GdkPixbuf *load_picture(Window *win, const char *path) {
    if (!win->pictures)
        win->pictures = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, drop_picture);
    struct stat file;
    if (stat(path, &file) || !S_ISREG(file.st_mode) || file.st_size > picture_encoded_limit) {
        g_hash_table_remove(win->pictures, path);
        return NULL;
    }
    Picture *entry = g_hash_table_lookup(win->pictures, path);
    if (entry) {
        if (same_picture_file(&file, &entry->file)) {
            g_queue_unlink(&win->recent_pictures, &entry->link);
            g_queue_push_head_link(&win->recent_pictures, &entry->link);
            return entry->image;
        }
        g_hash_table_remove(win->pictures, path);
    }
    GdkPixbuf *image = decode_picture(path, &file);
    if (!image) return NULL;
    gsize bytes = (gsize)gdk_pixbuf_get_rowstride(image) * gdk_pixbuf_get_height(image);
    if (bytes > picture_budget ||
        !picture_dimensions_allowed(gdk_pixbuf_get_width(image), gdk_pixbuf_get_height(image))) {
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

// Rune 4db55851 raster/windows.rs glyph_x (MIT). Quantize device pens
// before selecting a quarter pixel. Exact phase ties go toward positive x.
static float outline_pen_x(float x) {
    return floorf((roundf(x * 256.0f) / 256.0f + 0.125f) * 4.0f) / 4.0f;
}

// Rune 4db55851 rune-text-raster/atlas/place.rs uses quarter-pixel
// horizontal phases. Preserve Pango's advances and snap only the pens.
// Keep complex layouts, bitmap glyphs and fallback runs on Pango.
static gboolean outline_label(cairo_t *cr, PangoLayout *line, PangoLayoutLine *row,
                              double x, double y, double h, int height) {
    if (!row || !row->runs || pango_layout_get_line_count(line) != 1) return FALSE;
    PangoLayoutRun *run = row->runs->data;
    PangoFont *font = run->item->analysis.font;
    if (!PANGO_IS_CAIRO_FONT(font) || !PANGO_IS_FC_FONT(font)) return FALSE;
    FcBool scalable = FcFalse;
    FcPattern *pattern = pango_fc_font_get_pattern(PANGO_FC_FONT(font));
    if (!pattern || FcPatternGetBool(pattern,FC_SCALABLE,0,&scalable) != FcResultMatch || !scalable)
        return FALSE;
    cairo_scaled_font_t *scaled = pango_cairo_font_get_scaled_font(PANGO_CAIRO_FONT(font));
    if (!scaled) return FALSE;
    // Itemization can split one face into several visual runs. Preflight the
    // complete line so a later fallback never repaints an emitted prefix.
    int total = 0;
    for (GSList *it=row->runs; it; it=it->next) {
        PangoLayoutRun *part = it->data;
        PangoGlyphString *gs = part->glyphs;
        if (part->item->analysis.font != font || gs->num_glyphs <= 0 ||
            gs->num_glyphs > INT_MAX-total) return FALSE;
        for (int i=0; i<gs->num_glyphs; ++i) {
            if (gs->glyphs[i].glyph & PANGO_GLYPH_UNKNOWN_FLAG) return FALSE;
        }
        total += gs->num_glyphs;
    }
    // Rune atlas/place.rs places the transformed device pen. A scaled
    // group can move a local whole pixel between two device pixels.
    cairo_matrix_t m;
    cairo_get_matrix(cr,&m);
    if (m.xy != 0 || m.yx != 0 || !(m.xx > 0 && m.yy > 0)) return FALSE;
    cairo_glyph_t *glyphs = cairo_glyph_allocate(total);
    if (!glyphs) return FALSE;
    double sx, sy;
    cairo_surface_get_device_scale(cairo_get_target(cr),&sx,&sy);
    double tx = m.x0*sx, ty = m.y0*sy;
    sx *= m.xx;
    sy *= m.yy;
    double base = label_top(cr,line,y,h,height/(double)PANGO_SCALE) +
                  pango_layout_get_baseline(line)/(double)PANGO_SCALE;
    int count = 0;
    for (GSList *it=row->runs; it; it=it->next) {
        PangoLayoutRun *part = it->data;
        PangoGlyphString *gs = part->glyphs;
        double baseline = base - part->y_offset/(double)PANGO_SCALE;
        x += part->start_x_offset/(double)PANGO_SCALE;
        for (int i=0; i<gs->num_glyphs; ++i) {
            PangoGlyphInfo *g = &gs->glyphs[i];
            double px = x + g->geometry.x_offset/(double)PANGO_SCALE;
            x += g->geometry.width/(double)PANGO_SCALE;
            // Like Rune's Placed::Empty, keep the pen and emit no outline.
            if (g->glyph == PANGO_GLYPH_EMPTY) continue;
            double py = baseline + g->geometry.y_offset/(double)PANGO_SCALE;
            double dx = outline_pen_x((float)(px*sx+tx));
            double dy = roundf((float)(py*sy+ty));
            glyphs[count++] = (cairo_glyph_t){g->glyph,(dx-tx)/sx,(dy-ty)/sy};
        }
        x += part->end_x_offset/(double)PANGO_SCALE;
    }
    if (!count) { cairo_glyph_free(glyphs); return TRUE; }
    cairo_scaled_font_t *small = small_face(line);
    FT_UInt old;
    gboolean changed = small && x_height(small,SMALL_PPEM_LIMIT,&old);
    cairo_set_scaled_font(cr,scaled);
    cairo_set_tolerance(cr,0.001);
    cairo_new_path(cr);
    cairo_glyph_path(cr,glyphs,count);
    cairo_fill(cr);
    if (changed) x_height(small,old,NULL);
    cairo_glyph_free(glyphs);
    return TRUE;
}

// Use the active Cairo transform for Pango's glyph coverage. Only the
// clipped group is writable. The caller owns the lookup table.
static void mask_label(cairo_t *cr, PangoLayout *line, double x, double y,
                       double h, int height, const unsigned char *curve) {
    if (!grid_text(line)) { show_label(cr,line,x,y,h,height); return; }
    PangoLayoutLine *row = pango_layout_get_line_readonly(line,0);
    for (GSList *it = row ? row->runs : NULL; it; it = it->next) {
        PangoGlyphString *glyphs = ((PangoLayoutRun *)it->data)->glyphs;
        for (int i=0; i<glyphs->num_glyphs; ++i) {
            if (glyphs->glyphs[i].attr.is_color) { show_label(cr,line,x,y,h,height); return; }
        }
    }
    cairo_push_group_with_content(cr,CAIRO_CONTENT_COLOR_ALPHA);
    cairo_set_source_rgba(cr,1,1,1,1);
    if (!outline_label(cr,line,row,x,y,h,height)) show_label(cr,line,x,y,h,height);
    cairo_surface_t *mask = cairo_get_group_target(cr);
    if (cairo_surface_get_type(mask) == CAIRO_SURFACE_TYPE_IMAGE &&
        cairo_image_surface_get_format(mask) == CAIRO_FORMAT_ARGB32) {
        cairo_surface_flush(mask);
        unsigned char *data = cairo_image_surface_get_data(mask);
        int w = cairo_image_surface_get_width(mask), stride = cairo_image_surface_get_stride(mask);
        for (int j=0; data && j<cairo_image_surface_get_height(mask); ++j) {
            uint32_t *p = (uint32_t *)(data+(size_t)j*stride);
            for (int i=0; i<w; ++i) {
                uint32_t pixel;
                memcpy(&pixel,curve+4*(p[i] >> 24),sizeof pixel);
                p[i] = GUINT32_FROM_LE(pixel);
            }
        }
        cairo_surface_mark_dirty(mask);
        cairo_pop_group_to_source(cr);
        cairo_paint(cr);
    } else {
        cairo_pattern_t *pattern = cairo_pop_group(cr);
        cairo_mask(cr,pattern);
        cairo_pattern_destroy(pattern);
    }
}

void sui_render_premium(uint64_t id, uint32_t kind, float x, float y, float w, float h,
                        const char *s, size_t n, uint32_t a, uint32_t b, float radius, float width) {
    cairo_t *cr = context(id);
    if (!cr || w <= 0 || h <= 0) return;
    if (kind == 22) {
        // A one-frame presentation hint. The caller still owns the draw.
        Window *w = lookup(id);
        if (w) w->present_drag = TRUE;
        return;
    }
    if (kind == 11 || kind == 21) {
        size_t prefix = kind == 21 ? 1024 : 0;
        if (!s || n <= prefix || n-prefix > INT_MAX) return;
        PangoLayout *line = layout(cr,s+prefix,n-prefix,radius,b,kind == 11 ? &width : NULL);
        if (!line) return;
        int height;
        pango_layout_get_size(line,NULL,&height);
        sui_render_clip(id,x,y,w,h);
        color(cr,a);
        if (kind == 21) mask_label(cr,line,x,y,h,height,(const unsigned char *)s);
        else show_label(cr,line,x,y,h,height);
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
