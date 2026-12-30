// Exercise actual Pango shaping and Cairo paint layout without a display.
#include "../../native/desktop_linux.c"
#include <assert.h>
#include <sys/wait.h>
#include <unistd.h>

static const char path[] = "assets/sona/InterVariable.ttf";

static void mixed_stops(void) {
    // Rune 4db55851, rune-text/src/layout/cursor_tests.rs, RTL with an LTR number.
    const char text[] = "و123";
    const uint64_t edges[] = {0,2,3,4,5};
    float x[5];
    assert(sui_render_cursor_stops(text,5,13,400,edges,5,x,5));
    assert(x[4] < x[2] && x[2] < x[3] && x[3] < x[1] && x[1] < x[0]);
    for (unsigned i = 0; i < 5; ++i) {
        SuiCaret bar;
        assert(sui_render_caret(320,44,text,5,edges[i],13,400,&bar));
        assert(fabs(x[i]-bar.x) < 0.001);
    }
    const uint64_t split[] = {0,1,5}, duplicate[] = {0,2,2,5}, reversed[] = {0,4,2,5};
    assert(!sui_render_cursor_stops(text,5,13,400,split,3,x,5));
    assert(!sui_render_cursor_stops(text,5,13,400,duplicate,4,x,5));
    assert(!sui_render_cursor_stops(text,5,13,400,reversed,4,x,5));
    assert(!sui_render_cursor_stops(text,5,13,400,edges,5,x,4));
    assert(!sui_render_cursor_stops(text,5,13,400,NULL,5,x,5));
    assert(!sui_render_cursor_stops(text,5,13,400,edges,5,NULL,5));
    assert(!sui_render_cursor_stops(text,5,NAN,400,edges,5,x,5));
    assert(!sui_render_cursor_stops("xx\nyy",5,13,400,edges,5,x,5));
    assert(!sui_render_cursor_stops("xx\0yy",5,13,400,edges,5,x,5));
    assert(!sui_render_cursor_stops("\xff" "abcd",5,13,400,edges,5,x,5));
    assert(sui_render_cursor_stops(NULL,0,13,400,edges,1,x,5) && x[0] == 0);
    assert(sui_utf16_units("a🦊ב",0,7) == 4);
}

static void small_text(cairo_t *cr) {
    const char word[] = "AV";
    for (unsigned weight = 400; weight <= 600; weight += 100) {
        PangoLayout *line = layout(cr,word,2,13,weight,NULL);
        cairo_scaled_font_t *font = small_face(line);
        assert(font);
        int height;
        pango_layout_get_size(line,NULL,&height);
        // A caller can already have a nondefault setting on this FT_Face.
        FT_UInt initial, restored;
        assert(x_height(font,9,&initial));
        show_label(cr,line,0,0,20,height);
        assert(x_height(font,initial,&restored) && restored == 9);
        g_object_unref(line);
        Metrics pair, a, v;
        assert(sui_render_metrics(word,2,13,weight,&pair));
        assert(sui_render_metrics(word,1,13,weight,&a));
        assert(sui_render_metrics(word+1,1,13,weight,&v));
        assert(pair.width < a.width + v.width);
        SuiCaret caret;
        assert(sui_render_caret(160,20,word,2,2,13,weight,&caret));
        assert(fabs(caret.x-pair.width) < 0.01);
        assert(sui_render_hit(word,2,13,weight,caret.x) == 2);
    }
    PangoLayout *mono = layout(cr,word,2,13,0x53552000u | 400,NULL);
    assert(!small_face(mono));
    g_object_unref(mono);
}

static void cursor_height(cairo_t *cr) {
    const char *samples[] = {"hello", "שלום", "Start سلام عربي and עברית", "東京 🦊 a"};
    for (unsigned i = 0; i < G_N_ELEMENTS(samples); ++i) {
        const char *s = samples[i];
        size_t n = strlen(s);
        PangoLayout *line = layout(cr,s,n,13,400,NULL);
        int height;
        pango_layout_get_size(line,NULL,&height);
        SuiCaret first;
        assert(sui_render_caret(420,36,s,n,0,13,400,&first));
        assert(first.height >= 16 && first.y * 2 + first.height == 36);
        for (const char *p = s; ; p = g_utf8_next_char(p)) {
            SuiCaret painted = insertion_bar(line,(int)(p-s),36,height), measured;
            assert(sui_render_caret(420,36,s,n,p-s,13,400,&measured));
            assert(first.y == measured.y && first.height == measured.height);
            assert(measured.y == painted.y && measured.height == painted.height);
            if (!*p) break;
        }
        g_object_unref(line);
    }
}

static void plain_font(void) {
    assert(sui_render_install_font(path,sizeof(path)-1,0,0,0));
    mixed_stops();
    // A fallback script must not substitute a different space width.
    assert(face.coverage);
    Metrics blank;
    assert(sui_render_metrics(" ",1,13,400,&blank));
    const char *phrases[] = {"سلام عربي", "א ב", "אב  גד"};
    for (unsigned i = 0; i < G_N_ELEMENTS(phrases); ++i) {
        const char *phrase = phrases[i];
        size_t start = strchr(phrase,' ') - phrase, count = strspn(phrase+start," ");
        SuiCaret left, right;
        assert(sui_render_caret(320,44,phrase,strlen(phrase),start,13,400,&right));
        assert(sui_render_caret(320,44,phrase,strlen(phrase),start+count,13,400,&left));
        assert(fabs(right.x-left.x-count*blank.width) < 0.01);
    }
    const char *untouched[] = {"é V", "א \u0301ב", "א \u200dב", "一\u00a0二"};
    for (unsigned i = 0; i < G_N_ELEMENTS(untouched); ++i) {
        PangoLayout *line = layout(NULL,untouched[i],strlen(untouched[i]),13,400,NULL);
        assert(!pango_layout_get_attributes(line));
        g_object_unref(line);
    }
    const char *fallback[] = {"🧑🏽‍💻 東京 🦊", "हिन्दी में", "\U0010fffd א"};
    for (unsigned i = 0; i < G_N_ELEMENTS(fallback); ++i) {
        PangoLayout *line = layout(NULL,fallback[i],strlen(fallback[i]),13,400,NULL);
        int missing = pango_layout_get_unknown_glyphs_count(line);
        pango_layout_set_attributes(line,NULL);
        assert(pango_layout_get_unknown_glyphs_count(line) == missing);
        g_object_unref(line);
    }
    const char text[] = "Release";
    size_t n = sizeof(text)-1;
    Metrics body,display;
    assert(sui_render_metrics(text,n,16,500,&body));
    assert(sui_render_metrics(text,n,32,500,&display));
    Metrics small,spaced;
    assert(sui_render_metrics(text,n,13,400,&small));
    assert(fabs(small.height-16.0)<0.01 && fabs(small.baseline-13.0)<0.01);
    assert(sui_render_tracked_metrics(text,n,13,400,0.5f,&spaced));
    assert(fabs(spaced.width-small.width-0.5*(n-1))<0.01);
    assert(spaced.height == small.height && spaced.baseline == small.baseline);
    // Plain Inter uses the font's text design even in a large heading.
    assert(fabs(display.width - 2*body.width) < 0.05);
    for (size_t i = 0; i <= n; i++) {
        SuiCaret bar;
        assert(sui_render_caret(320,44,text,n,i,32,500,&bar));
        assert(sui_render_hit(text,n,32,500,bar.x) == i);
        if (i == n) assert(fabs(bar.x-display.width) < 0.01);
    }
    cairo_surface_t *surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32,640,160);
    const char *samples[] = {text,"ABC 漢字","A\xcc\x81 β"};
    for (int scale = 1; scale <= 2; scale++) {
        cairo_surface_set_device_scale(surface,scale,scale);
        cairo_t *cr = cairo_create(surface);
        small_text(cr);
        cursor_height(cr);
        for (size_t i = 0; i < G_N_ELEMENTS(samples); i++) {
            PangoLayout *line = layout(cr,samples[i],strlen(samples[i]),16,400,NULL);
            const char *axes = pango_font_description_get_variations(pango_layout_get_font_description(line));
            assert(axes && strstr(axes,"opsz=14"));
            int height;
            pango_layout_get_size(line,NULL,&height);
            double top = label_top(cr,line,0,28,height/(double)PANGO_SCALE);
            double baseline = top + pango_layout_get_baseline(line)/(double)PANGO_SCALE;
            // One primary baseline even when Pango chooses a fallback run.
            assert(fabs(baseline - (scale == 1 ? 20.0 : 19.5)) < 0.01);
            g_object_unref(line);
            // Numeric segments at 13 DIP sit on the primary face baseline.
            line = layout(cr,samples[i],strlen(samples[i]),13,400,NULL);
            pango_layout_get_size(line,NULL,&height);
            top = label_top(cr,line,0,18,height/(double)PANGO_SCALE);
            baseline = top + pango_layout_get_baseline(line)/(double)PANGO_SCALE;
            assert(fabs(baseline - (scale == 1 ? 14.0 : 13.5)) < 0.01);
            g_object_unref(line);
        }
        cairo_destroy(cr);
    }
    cairo_surface_destroy(surface);
}

int main(void) {
    // Font selection lasts for the process. Exercise both public modes in
    // fresh contexts without resetting any of the backend's private state.
    pid_t child = fork();
    assert(child >= 0);
    if (!child) { plain_font(); _exit(0); }
    int status = 0;
    assert(waitpid(child,&status,0) == child && WIFEXITED(status) && WEXITSTATUS(status) == 0);
    assert(!sui_render_install_font("missing.ttf",11,0,0,0));
    assert(!sui_render_install_font("x\0y",3,0,0,0));
    assert(sui_render_install_font(path,sizeof(path)-1,-0.25f,24,-0.025f));
    assert(!sui_render_install_font(path,sizeof(path)-1,0,0,0));
    assert(face.map != pango_cairo_font_map_get_default());
    assert(!face.options && !face.coverage && face.variable_file);
    cairo_surface_t *surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32,400,80);
    cairo_t *cr = cairo_create(surface);
    const char text[] = "Release";
    size_t n = sizeof(text)-1;
    Metrics tracked;
    assert(!sui_render_tracked_metrics(text,n,16,650,NAN,&tracked));
    assert(!sui_render_tracked_metrics(text,n,16,650,INFINITY,&tracked));
    const float sizes[] = {13,16,17.25f,40};
    for (size_t j = 0; j < G_N_ELEMENTS(sizes); j++) {
        float size = sizes[j];
        PangoLayout *line = layout(cr,text,n,size,650,NULL);
        if (size == 17.25f) {
            const char *axes = pango_font_description_get_variations(pango_layout_get_font_description(line));
            assert(axes && strstr(axes,"opsz=17.25"));
        }
        PangoLayoutRun *run = pango_layout_get_line_readonly(line,0)->runs->data;
        FcPattern *pattern = pango_fc_font_get_pattern(PANGO_FC_FONT(run->item->analysis.font));
        FcChar8 *file = NULL;
        assert(FcPatternGetString(pattern,FC_FILE,0,&file) == FcResultMatch);
        assert(!strcmp((const char *)file,face.variable_file));
        PangoFontDescription *actual = pango_font_describe(run->item->analysis.font);
        assert(!strcmp(pango_font_description_get_family(actual),"Inter"));
        pango_font_description_free(actual);
        PangoAttrIterator *it = pango_attr_list_get_iterator(pango_layout_get_attributes(line));
        PangoAttrInt *gap = (PangoAttrInt *)pango_attr_iterator_get(it,PANGO_ATTR_LETTER_SPACING);
        assert(gap && gap->value == (size < 24 ? -256 : -1024));
        pango_attr_iterator_destroy(it);
        Metrics measured;
        int width;
        pango_layout_get_size(line,&width,NULL);
        assert(sui_render_metrics(text,n,size,650,&measured));
        assert(measured.width == width/(float)PANGO_SCALE);
        assert(sui_render_tracked_metrics(text,n,size,650,0,&tracked) && tracked.width == measured.width);
        const float gaps[] = {-0.75f,1.25f};
        for (size_t k = 0; k < G_N_ELEMENTS(gaps); k++) {
            PangoLayout *explicit_line = layout(cr,text,n,size,650,&gaps[k]);
            pango_layout_get_size(explicit_line,&width,NULL);
            assert(sui_render_tracked_metrics(text,n,size,650,gaps[k],&tracked));
            assert(tracked.width == width/(float)PANGO_SCALE);
            // For this ASCII sample Pango spaces the gaps, excluding both outside edges.
            track_layout(explicit_line,0);
            pango_layout_get_size(explicit_line,&width,NULL);
            assert(tracked.width == width/(float)PANGO_SCALE + (n-1)*gaps[k]);
            g_object_unref(explicit_line);
        }
        for (size_t i = 0; i <= n; i++) {
            SuiCaret caret;
            assert(sui_render_caret(400,80,text,n,i,size,650,&caret));
            assert(sui_render_hit(text,n,size,650,caret.x) == i);
        }
        g_object_unref(line);
    }
    PangoLayout *mono = layout(NULL,text,n,16,0x53552000u | 400,NULL);
    assert(!pango_layout_get_attributes(mono));
    g_object_unref(mono);
    cairo_destroy(cr);
    cairo_surface_destroy(surface);
    puts("PASS private Inter, scoped FreeType settings, optical size, kerning, fallback baselines, tracked metrics, caret and hit testing");
}
