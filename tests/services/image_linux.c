// Exercise the window cache with real PNGs, without a display.
#include "../../native/desktop_linux.c"
#include <assert.h>
#include <unistd.h>

static void write_png(const char *path, int w, int h, guint32 color) {
    GdkPixbuf *image = gdk_pixbuf_new(GDK_COLORSPACE_RGB, TRUE, 8, w, h);
    gdk_pixbuf_fill(image, color);
    assert(gdk_pixbuf_save(image, path, "png", NULL, NULL));
    g_object_unref(image);
}

int main(void) {
    char *cwd = g_get_current_dir(), *dir = g_dir_make_tmp("salty-images-XXXXXX", NULL);
    assert(dir && !chdir(dir));
    Window win = {0};
    assert(picture_read_size(0, 16384) == 16384);
    assert(picture_read_size(picture_encoded_limit - 7, 16384) == 8);
    assert(picture_read_size(picture_encoded_limit, 16384) == 1);
    assert(picture_read_size(picture_encoded_limit + 1, 16384) == 0);
    write_png("cover", 1, 1, 0xff0000ff);
    // A replacement between metadata lookup and open must never be
    // published under the original identity or block on a special file.
    struct stat expected;
    assert(!stat("cover", &expected));
    write_png("swapped", 1, 1, 0xff0000ff);
    assert(!decode_picture("swapped", &expected) && !unlink("swapped"));
    assert(!mkfifo("swapped", 0600));
    assert(!decode_picture("swapped", &expected) && !unlink("swapped"));
    for (int vertical = 0; vertical < 2; ++vertical) {
        write_png("edge", vertical ? 1 : 8192, vertical ? 8192 : 1, 0xffffffff);
        assert(load_picture(&win, "edge"));
        write_png("edge", vertical ? 1 : 8193, vertical ? 8193 : 1, 0xffffffff);
        assert(!load_picture(&win, "edge") && !win.picture_bytes);
    }
    assert(!unlink("edge"));
    assert(load_picture(&win, "cover"));
    assert(!truncate("cover", 256 * 1024 * 1024 + 1));
    assert(!load_picture(&win, "cover") && !win.picture_bytes);
    write_png("cover", 1, 1, 0xff0000ff);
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
    // Rune cache_tests.rs keeps existing handles valid after invalidation.
    // Hold an independent reference and observe release of the final owner.
    GdkPixbuf *held = g_object_ref(load_picture(&win, "0"));
    gpointer live = held;
    g_object_add_weak_pointer(G_OBJECT(held), &live);
    write_png("replacement", 1, 1, 0x0000ffff);
    assert(!rename("replacement", "cover"));
    assert(gdk_pixbuf_get_pixels(load_picture(&win, "0"))[2] == 255);
    assert(!unlink("cover") && !load_picture(&win, "0"));
    assert(!g_hash_table_contains(win.pictures, "0"));
    assert(live == held && gdk_pixbuf_get_pixels(held)[0] == 255 && !gdk_pixbuf_get_pixels(held)[2]);
    g_object_unref(held);
    assert(!live);

    // A failed decode must release the stale entry and permit a fresh load.
    write_png("cover", 1, 1, 0x00ff00ff);
    live = load_picture(&win, "0");
    assert(live);
    g_object_add_weak_pointer(G_OBJECT(live), &live);
    assert(!truncate("cover", 1));
    assert(!load_picture(&win, "0") && !live && !g_hash_table_contains(win.pictures, "0"));
    write_png("cover", 1, 1, 0x00ff00ff);
    assert(gdk_pixbuf_get_pixels(load_picture(&win, "0"))[1] == 255);

    // Five 20.25 MiB decodes exceed the byte budget independently of path count.
    write_png("cover", 2304, 2304, 0xffffffff);
    for (int i = 0; i <= picture_limit; ++i) {
        char path[32];
        snprintf(path, sizeof(path), "%d", i);
        if (i < 5) {
            GdkPixbuf *decoded = load_picture(&win, path);
            assert(decoded);
            if (i == 0) {
                live = decoded;
                g_object_add_weak_pointer(G_OBJECT(decoded), &live);
            }
            if (i == 3) assert(live);
            if (i == 4) assert(!live);
        }
        assert(!unlink(path));
    }
    assert(win.picture_bytes == 4u * 2304 * 2304 * 4);
    assert(g_hash_table_size(win.pictures) == 4 && !g_hash_table_contains(win.pictures, "0"));
    // Closing a window releases its cache reference without revoking
    // independently retained pixels.
    Picture *last = g_hash_table_lookup(win.pictures, "4");
    assert(last);
    held = g_object_ref(last->image);
    live = held;
    g_object_add_weak_pointer(G_OBJECT(held), &live);
    g_hash_table_unref(win.pictures);
    assert(live && gdk_pixbuf_get_width(held) == 2304);
    g_object_unref(held);
    assert(!live);
    assert(!win.picture_bytes && g_queue_is_empty(&win.recent_pictures));
    assert(!unlink("cover") && !chdir(cwd) && !rmdir(dir));
    g_free(cwd);
    g_free(dir);
    puts("PASS warm 17-image reuse, LRU, retained references, decode recovery and cache bounds");
}
