// Exercise the window cache with real PNGs, without a display.
#include "../../native/desktop_linux.c"
#include <assert.h>
#include <unistd.h>

static void write_png(const char *path, int side, guint32 color) {
    GdkPixbuf *image = gdk_pixbuf_new(GDK_COLORSPACE_RGB, TRUE, 8, side, side);
    gdk_pixbuf_fill(image, color);
    assert(gdk_pixbuf_save(image, path, "png", NULL, NULL));
    g_object_unref(image);
}

int main(void) {
    char *cwd = g_get_current_dir(), *dir = g_dir_make_tmp("salty-images-XXXXXX", NULL);
    assert(dir && !chdir(dir));
    Window win = {0};
    write_png("cover", 1, 0xff0000ff);
    GdkPixbuf *first[17];
    for (int i = 0; i <= picture_limit; ++i) {
        char path[32];
        snprintf(path, sizeof(path), "%d", i);
        assert(!symlink("cover", path));
        GdkPixbuf *image = load_picture(&win, path);
        assert(image);
        if (i < 17) first[i] = g_object_ref(image);
        if (i == 16) {
            for (int j = 0; j < 17; ++j) {
                snprintf(path, sizeof(path), "%d", j);
                assert(load_picture(&win, path) == first[j]);
                g_object_unref(first[j]);
            }
        }
        if (i == picture_limit - 1) assert(load_picture(&win, "0"));
    }
    assert(g_hash_table_size(win.pictures) == picture_limit);
    assert(g_hash_table_contains(win.pictures, "0") && !g_hash_table_contains(win.pictures, "1"));
    write_png("replacement", 1, 0x0000ffff);
    assert(!rename("replacement", "cover"));
    assert(gdk_pixbuf_get_pixels(load_picture(&win, "0"))[2] == 255);
    assert(!unlink("cover") && !load_picture(&win, "0"));
    assert(!g_hash_table_contains(win.pictures, "0"));

    // Five 20.25 MiB decodes exceed the byte budget independently of path count.
    write_png("cover", 2304, 0xffffffff);
    for (int i = 0; i <= picture_limit; ++i) {
        char path[32];
        snprintf(path, sizeof(path), "%d", i);
        if (i < 5) assert(load_picture(&win, path));
        assert(!unlink(path));
    }
    assert(win.picture_bytes == 4u * 2304 * 2304 * 4);
    assert(g_hash_table_size(win.pictures) == 4 && !g_hash_table_contains(win.pictures, "0"));
    g_hash_table_unref(win.pictures);
    assert(!win.picture_bytes && g_queue_is_empty(&win.recent_pictures));
    assert(!unlink("cover") && !chdir(cwd) && !rmdir(dir));
    g_free(cwd);
    g_free(dir);
    puts("PASS warm 17-image reuse, LRU, replacement, removal and cache bounds");
}
