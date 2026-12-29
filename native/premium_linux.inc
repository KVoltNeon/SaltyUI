#include "path_stream.h"

static void add_color(cairo_pattern_t *pattern, double t, uint32_t c) {
    cairo_pattern_add_color_stop_rgba(pattern, t, (c >> 24)/255., ((c >> 16)&255)/255.,
                                      ((c >> 8)&255)/255., (c&255)/255.);
}

void sui_render_premium(uint64_t id, uint32_t kind, float x, float y, float w, float h,
                        const char *s, size_t n, uint32_t a, uint32_t b, float radius, float width) {
    cairo_t *cr = context(id);
    if (!cr || w <= 0 || h <= 0) return;
    if (kind == 11) {
        PangoLayout *line = layout(cr,s,n,radius,b);
        if (!line) return;
        PangoAttrList *attrs = pango_attr_list_new();
        int spacing = (int)CLAMP((double)width*PANGO_SCALE, G_MININT, G_MAXINT);
        pango_attr_list_insert(attrs,pango_attr_letter_spacing_new(spacing));
        pango_layout_set_attributes(line,attrs);
        pango_attr_list_unref(attrs);
        int height;
        pango_layout_get_size(line,NULL,&height);
        sui_render_clip(id,x,y,w,h);
        color(cr,a);
        cairo_move_to(cr,x,y+(h-height/(double)PANGO_SCALE)*0.5);
        pango_cairo_show_layout(cr,line);
        cairo_new_path(cr);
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
            Window *win = lookup(id);
            if (!win->pictures)
                win->pictures = g_hash_table_new_full(g_str_hash, g_str_equal, g_free, g_object_unref);
            gchar *path = g_strndup(s, n);
            GdkPixbuf *image = g_hash_table_lookup(win->pictures, path);
            if (!image) {
                int iw, ih;
                if (gdk_pixbuf_get_file_info(path, &iw, &ih) && iw > 0 && ih > 0 && (int64_t)iw*ih <= 16777216)
                    image = gdk_pixbuf_new_from_file(path, NULL);
                if (image) {
                    if (g_hash_table_size(win->pictures) >= 16) g_hash_table_remove_all(win->pictures);
                    g_hash_table_insert(win->pictures, g_strdup(path), image);
                }
            }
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
