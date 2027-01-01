// Test-only single translation unit for access to the real drawing area and queue.
#include "../../native/desktop_linux.c"
typedef SemanticEntry PickerEntry;
#include "picker_fixture.h"

static gboolean has_state(AtkObject *obj, AtkStateType state) {
    AtkStateSet *set = atk_object_ref_state_set(obj);
    gboolean result = atk_state_set_contains_state(set, state);
    g_object_unref(set);
    return result;
}

#if ATK_CHECK_VERSION(2,50,0)
static void notification(AtkObject *obj, const char *message, int priority, int *events) {
    CHECK(atk_object_get_n_accessible_children(obj) == 3);
    CHECK(priority == (*events == 1 ? ATK_LIVE_ASSERTIVE : ATK_LIVE_POLITE));
    CHECK(!strcmp(message, *events == 1 ? "Offline" : *events == 0 ? "Saved. Version 1" : "Saved. Version 2"));
    ++*events;
}
#endif

static void bounds_changed(AtkComponent *node, AtkRectangle *rect, unsigned *events) {
    gint x, y, w, h;
    atk_component_get_extents(node, &x, &y, &w, &h, ATK_XY_WINDOW);
    CHECK(rect->x == x && rect->y == y && rect->width == w && rect->height == h);
    ++*events;
}

static void mixed_changed(AtkObject *obj, const char *name, gboolean on, unsigned *events) {
    CHECK(!strcmp(name, "indeterminate") && has_state(obj, ATK_STATE_INDETERMINATE) == on);
    ++*events;
}

static void change_count(AtkObject *obj, const char *name, gboolean on, unsigned *events) {
    AtkStateType state = atk_state_type_for_name(name);
    CHECK(state != ATK_STATE_INVALID && has_state(obj, state) == on);
    ++events[state];
}

static void observe_added(AtkObject *parent, guint index, AtkObject *node, unsigned *events) {
    g_signal_connect(node, "state-change", G_CALLBACK(change_count), events);
}

static void check_insertions(uint64_t token, AtkObject *parent) {
    const PickerEntry rows[] = {
        {730, SUI_BUTTON, 0, 0, 0, 120, 20}, {731, SUI_PROGRESS_BAR, 2, 0, 20, 100, 12}
    };
    const char labels[] = "Start\0\0Transfer\0" "42%\0";
    unsigned events[ATK_STATE_LAST_DEFINED] = {0};
    gulong added = g_signal_connect(parent, "children-changed::add", G_CALLBACK(observe_added), events);
    CHECK(sui_accessibility_publish(token, rows, 2, labels, sizeof labels - 1));
    g_signal_handler_disconnect(parent, added);
    for (int i = 0; i < 2; ++i) {
        AtkObject *child = atk_object_ref_accessible_child(parent, i);
        CHECK(child && has_state(child, ATK_STATE_ENABLED) == (i == 0));
        CHECK(g_signal_handlers_disconnect_by_data(child, events) == 1);
        g_object_unref(child);
    }
    for (int i = 0; i < ATK_STATE_LAST_DEFINED; ++i) CHECK(events[i] == 0);
}

static void check_data_changes(uint64_t token, AtkObject *parent) {
    PickerEntry row = {750, SUI_TREE_ITEM, 0, 0, 0, 100, 20};
    const char text[] = "Value\0\0";
    CHECK(sui_accessibility_publish(token, &row, 1, text, sizeof text - 1));
    AtkObject *node = atk_object_ref_accessible_child(parent, 0);
    unsigned events[ATK_STATE_LAST_DEFINED] = {0};
    g_signal_connect(node, "state-change", G_CALLBACK(change_count), events);
    const unsigned states[] = {32, 16, 16, 32, 0, 2, 0};
    for (unsigned i = 0; i < G_N_ELEMENTS(states); ++i) {
        row.state = states[i];
        CHECK(sui_accessibility_publish(token, &row, 1, text, sizeof text - 1));
    }
    CHECK(events[ATK_STATE_EXPANDABLE] == 2 && events[ATK_STATE_EXPANDED] == 2);
    CHECK(events[ATK_STATE_FOCUSABLE] == 2 && events[ATK_STATE_SELECTABLE] == 2);
    CHECK(events[ATK_STATE_SENSITIVE] == 2 && events[ATK_STATE_ENABLED] == 2);
    row.state = SUI_BUSY;
    for (int i = 0; i < 2; ++i)
        CHECK(sui_accessibility_publish(token, &row, 1, text, sizeof text - 1));
    CHECK(events[ATK_STATE_BUSY] == 1 && has_state(node, ATK_STATE_BUSY));
    CHECK(has_state(node, ATK_STATE_ENABLED) && !has_state(node, ATK_STATE_INDETERMINATE));
    row.state = 0;
    CHECK(sui_accessibility_publish(token, &row, 1, text, sizeof text - 1));
    CHECK(events[ATK_STATE_BUSY] == 2 && !has_state(node, ATK_STATE_BUSY));
    row.role = SUI_SPIN_BUTTON;
    CHECK(sui_accessibility_publish(token, &row, 1, text, sizeof text - 1));
    CHECK(events[ATK_STATE_SELECTABLE] == 3 && has_state(node, ATK_STATE_EDITABLE));
    row.state = 256;
    CHECK(sui_accessibility_publish(token, &row, 1, text, sizeof text - 1));
    CHECK(events[ATK_STATE_EDITABLE] == 2 && !has_state(node, ATK_STATE_EDITABLE));
    row.role = SUI_COLUMN_HEADER;
    CHECK(sui_accessibility_publish(token, &row, 1, text, sizeof text - 1));
    CHECK(events[ATK_STATE_FOCUSABLE] == 3 && !has_state(node, ATK_STATE_FOCUSABLE));
    g_signal_handlers_disconnect_by_data(node, events);
    g_object_unref(node);
}

static void check_text_request(uint64_t token, const char *request) {
    Message *m = g_queue_peek_tail(&queue);
    CHECK(m && m->packet.window == token && m->packet.kind == SELECT_TEXT && m->packet.key == 771);
    CHECK(m->length == strlen(request) && !memcmp(m->bytes,request,m->length));
}

static void changed_text(AtkText *node, gint pos, gint len, const char *text, unsigned *events) {
    CHECK(pos == 2 && len == 1);
    CHECK(!strcmp(text,*events ? "雪" : "🙂"));
    CHECK(atk_text_get_character_at_offset(node,2) == g_utf8_get_char(text));
    ++*events;
}
static void moved_caret(AtkText *node, gint pos, unsigned *events) {
    CHECK(pos == atk_text_get_caret_offset(node));
    ++*events;
}
static void changed_selection(AtkText *node, unsigned *events) {
    CHECK(!atk_text_get_n_selections(node));
    ++*events;
}

static void removed_action(AtkObject *parent, guint index, AtkObject *child, unsigned *stage) {
    CHECK(*stage == 0 && index == 0 && !atk_object_get_n_accessible_children(parent));
    CHECK(!atk_object_get_parent(child) && atk_object_get_index_in_parent(child) == -1);
    CHECK(!atk_action_get_n_actions(ATK_ACTION(child)) && !atk_action_do_action(ATK_ACTION(child),0));
    ++*stage;
}

static void retired_action(AtkObject *child, const char *state, gboolean on, unsigned *stage) {
    CHECK(*stage == 1 && !strcmp(state,"defunct") && on && has_state(child,ATK_STATE_DEFUNCT));
    ++*stage;
}

// Rune linux/adapter_subtree_tests.rs orders removal before the defunct notification.
static void check_action_close(uint64_t token, AtkObject *parent) {
    PickerEntry row = {793,SUI_GROUP,0,0,0,100,20};
    const char labels[] = "Row\0\0";
    int32_t id = 10;
    CHECK(sui_accessibility_publish_actions(token,&row,1,labels,sizeof labels-1,0,0,0,44,
        NULL,0,&row.key,1,&id,1,"Open",5));
    AtkObject *child = atk_object_ref_accessible_child(parent,0);
    CHECK(child && atk_object_get_parent(child) == parent && atk_object_get_index_in_parent(child) == 0);
    CHECK(atk_action_get_n_actions(ATK_ACTION(child)) == 1);
    unsigned stage = 0;
    g_object_ref(parent);
    gulong removed = g_signal_connect(parent,"children-changed::remove",G_CALLBACK(removed_action),&stage);
    g_signal_connect(child,"state-change::defunct",G_CALLBACK(retired_action),&stage);
    sui_close(token);
    CHECK(stage == 2 && !atk_action_do_action(ATK_ACTION(child),0));
    CHECK(!atk_action_get_name(ATK_ACTION(child),0) && !atk_component_grab_focus(ATK_COMPONENT(child)));
    if (g_signal_handler_is_connected(parent,removed)) g_signal_handler_disconnect(parent,removed);
    g_object_unref(child);
    g_object_unref(parent);
}

// Rune linux/node_tests.rs custom actions, plus ownership and stale object cases.
static void check_custom_actions(uint64_t token, AtkObject *parent) {
    PickerEntry rows[] = {{791,SUI_GROUP,0,0,0,100,20}, {792,SUI_BUTTON,0,0,20,100,20}};
    const char labels[] = "Row\0\0Item\0\0";
    const uint64_t keys[] = {791,791,792};
    int32_t ids[] = {10,20,-30};
    char names[] = "Open\0More\0Pin 雪\0";
    CHECK(sui_accessibility_publish_actions(token,rows,2,labels,sizeof labels-1,0,0,0,42,
        NULL,0,keys,3,ids,3,names,sizeof names-1));
    AtkObject *row = atk_object_ref_accessible_child(parent,0);
    AtkObject *button = atk_object_ref_accessible_child(parent,1);
    AtkAction *a = ATK_ACTION(row), *b = ATK_ACTION(button);
    names[0] = 'X';
    ids[1] = 21;
    CHECK(atk_action_get_n_actions(a) == 2 && !strcmp(atk_action_get_name(a,0),"Open"));
    CHECK(!strcmp(atk_action_get_name(a,1),"More") && !atk_action_do_action(a,2));
    CHECK(atk_action_get_n_actions(b) == 2 && !strcmp(atk_action_get_name(b,0),"click"));
    CHECK(!strcmp(atk_action_get_name(b,1),"Pin 雪") && !atk_action_do_action(b,-1));
    CHECK(!sui_accessibility_publish_actions(token,rows,2,labels,sizeof labels-1,0,0,0,43,
        NULL,0,keys,3,ids,3,names,sizeof names-2));
    CHECK(atk_action_do_action(a,1));
    Message *m = g_queue_peek_tail(&queue);
    const char expected[] = "{\"revision\":42,\"id\":20}";
    CHECK(m && m->packet.kind == CUSTOM_ACTION && m->packet.key == 791 && m->packet.window == token);
    CHECK(m->length == sizeof expected-1 && !memcmp(m->bytes,expected,m->length));
    CHECK(atk_action_do_action(b,0));
    CHECK(((Message *)g_queue_peek_tail(&queue))->packet.kind == ACTIVATE);
    CHECK(atk_action_do_action(b,1));
    m = g_queue_peek_tail(&queue);
    const char pin[] = "{\"revision\":42,\"id\":-30}";
    CHECK(m->packet.kind == CUSTOM_ACTION && m->packet.key == 792);
    CHECK(m->length == sizeof pin-1 && !memcmp(m->bytes,pin,m->length));
    unsigned queued = queue.length;
    rows[0].state = 2;
    CHECK(sui_accessibility_publish_actions(token,rows,2,labels,sizeof labels-1,0,0,0,43,
        NULL,0,keys,3,ids,3,names,sizeof names-1));
    CHECK(!atk_action_get_n_actions(a) && !atk_action_do_action(a,0));
    CHECK(sui_accessibility_publish(token,rows,2,labels,sizeof labels-1));
    CHECK(atk_action_get_n_actions(b) == 1 && !atk_action_do_action(b,1));
    CHECK(sui_accessibility_publish(token,NULL,0,NULL,0));
    CHECK(has_state(button,ATK_STATE_DEFUNCT) && !atk_action_do_action(b,0) && queue.length == queued);
    g_object_unref(row);
    g_object_unref(button);
}

static void check_editor_text(uint64_t token, AtkObject *parent) {
    PickerEntry row = {771, SUI_EDITOR, 1 | 128, 0, 0, 180, 44};
    const char value[] = "Body\0Aé🙂 e\u0301\nNext\0";
    CHECK(sui_accessibility_publish_editor(token,&row,1,value,sizeof value-1,771,7,1,42));
    AtkObject *node = atk_object_ref_accessible_child(parent,0);
    CHECK(ATK_IS_TEXT(node) && !ATK_IS_EDITABLE_TEXT(node));
    CHECK(has_state(node, ATK_STATE_SELECTABLE_TEXT) && !has_state(node, ATK_STATE_SELECTABLE));
    AtkText *text = ATK_TEXT(node);
    CHECK(atk_text_get_character_count(text) == 11 && atk_text_get_character_at_offset(text,2) == 0x1f642);
    CHECK(!atk_text_get_character_at_offset(text,11));
    gchar *part = atk_text_get_text(text,1,3);
    CHECK(part && !strcmp(part,"é🙂"));
    g_free(part);
    gint a, b;
    part = atk_text_get_string_at_offset(text,8,ATK_TEXT_GRANULARITY_LINE,&a,&b);
    CHECK(part && !strcmp(part,"Next") && a == 7 && b == 11);
    g_free(part);
    CHECK(atk_text_get_n_selections(text) == 1 && atk_text_get_caret_offset(text) == 1);
    part = atk_text_get_selection(text,0,&a,&b);
    CHECK(part && !strcmp(part,"é🙂") && a == 1 && b == 3);
    g_free(part);
    CHECK(atk_text_set_selection(text,0,1,3));
    check_text_request(token,"[42,1,7]");
    CHECK(atk_text_set_caret_offset(text,3));
    check_text_request(token,"[42,7,7]");
    CHECK(atk_text_remove_selection(text,0));
    check_text_request(token,"[42,1,1]");
    CHECK(atk_text_add_selection(text,3,-1));
    check_text_request(token,"[42,7,16]");
    unsigned queued = queue.length;
    CHECK(!atk_text_set_caret_offset(text,12) && !atk_text_set_selection(text,1,1,3));
    CHECK(!atk_text_set_selection(text,0,-1,3) && !atk_text_set_selection(text,0,1,-2));
    CHECK(!sui_accessibility_publish_editor(token,&row,1,value,sizeof value-1,771,2,1,43));
    const char malformed[] = "Body\0\x80\0";
    CHECK(!sui_accessibility_publish(token,&row,1,malformed,sizeof malformed-1));
    CHECK(queue.length == queued && atk_text_get_caret_offset(text) == 1);
    unsigned edits = 0, moves = 0, selections = 0;
    g_signal_connect(node,"text-remove",G_CALLBACK(changed_text),&edits);
    g_signal_connect(node,"text-insert",G_CALLBACK(changed_text),&edits);
    g_signal_connect(node,"text-caret-moved",G_CALLBACK(moved_caret),&moves);
    g_signal_connect(node,"text-selection-changed",G_CALLBACK(changed_selection),&selections);
    const char update[] = "Body\0Aé雪 e\u0301\nNext\0";
    row.state |= 256;
    for (int i=0;i<2;++i)
        CHECK(sui_accessibility_publish_editor(token,&row,1,update,sizeof update-1,771,6,6,44+i));
    CHECK(edits == 2 && moves == 1 && selections == 1);
    CHECK(has_state(node, ATK_STATE_SELECTABLE_TEXT));
    CHECK(!has_state(node,ATK_STATE_EDITABLE) && atk_text_set_selection(text,0,3,1));
    check_text_request(token,"[45,6,1]");
    queued = queue.length;
    const unsigned invalid[] = {0, 1 | 2, 1 | SUI_OFFSCREEN};
    for (unsigned i=0;i<G_N_ELEMENTS(invalid);++i) {
        row.state = invalid[i];
        CHECK(sui_accessibility_publish_editor(token,&row,1,update,sizeof update-1,771,6,6,46+i));
        CHECK(atk_text_get_caret_offset(text) == -1 && !atk_text_set_caret_offset(text,1));
    }
    row.role = SUI_BUTTON;
    row.state = 0;
    const char label[] = "Body\0\0";
    CHECK(sui_accessibility_publish(token,&row,1,label,sizeof label-1));
    AtkObject *button = atk_object_ref_accessible_child(parent,0);
    CHECK(button && !ATK_IS_TEXT(button) && has_state(node,ATK_STATE_DEFUNCT));
    CHECK(!atk_text_get_character_count(text) && !atk_text_set_caret_offset(text,0) && queue.length == queued);
    g_object_unref(button);
    g_object_unref(node);
    row.role = SUI_EDITOR;
    row.state = SUI_MASKED;
    CHECK(sui_accessibility_publish(token,&row,1,label,sizeof label-1));
    AtkObject *masked = atk_object_ref_accessible_child(parent,0);
    CHECK(masked && !ATK_IS_TEXT(masked) && !has_state(masked, ATK_STATE_SELECTABLE_TEXT));
    g_object_unref(masked);
}

static unsigned activations(uint64_t token) {
    unsigned count = 0;
    for (GList *it = queue.head; it; it = it->next) {
        SuiEvent event = ((Message *)it->data)->packet;
        if (event.kind != ACTIVATE) continue;
        CHECK(event.window == token && event.key == 502);
        ++count;
    }
    return count;
}

// Send events through the drawing area's GTK handler. A smooth device can
// deliver an integral delta, so the packet must also preserve the source.
static SuiEvent route(GtkWidget *area, GdkEvent *event) {
    guint length = queue.length;
    event->any.window = g_object_ref(gtk_widget_get_window(area));
    GdkSeat *seat = gdk_display_get_default_seat(gtk_widget_get_display(area));
    gdk_event_set_device(event, event->type == GDK_KEY_PRESS ?
        gdk_seat_get_keyboard(seat) : gdk_seat_get_pointer(seat));
    CHECK(gtk_widget_event(area, event));
    gdk_event_free(event);
    CHECK(queue.length == length + 1);
    return ((Message *)g_queue_peek_tail(&queue))->packet;
}

static void menu_input(uint64_t token) {
    GtkWidget *area = lookup(token)->area;
    for (int i = 0; i < 2; ++i) {
        GdkEvent *key = gdk_event_new(GDK_KEY_PRESS);
        key->key.keyval = i ? GDK_KEY_F10 : GDK_KEY_Menu;
        key->key.state = i ? GDK_SHIFT_MASK : 0;
        SuiEvent packet = route(area, key);
        CHECK(packet.window == token && packet.kind == KEY_DOWN && packet.key == (i ? 121 : 93));
        CHECK(packet.modifiers == (unsigned)i);
        GdkEvent *button = gdk_event_new(i ? GDK_BUTTON_RELEASE : GDK_BUTTON_PRESS);
        button->button.button = 3;
        button->button.x = 55.5;
        button->button.y = 24 + i;
        packet = route(area, button);
        CHECK(packet.kind == (i ? POINTER_UP : POINTER_DOWN) && packet.key == 2);
        CHECK(packet.x == 55.5f && packet.y == 24 + i);
        GdkEvent *scroll = gdk_event_new(GDK_SCROLL);
        scroll->scroll.direction = i ? GDK_SCROLL_SMOOTH : GDK_SCROLL_DOWN;
        scroll->scroll.delta_y = 1;
        packet = route(area, scroll);
        CHECK(packet.kind == WHEEL && packet.key == (unsigned)i && packet.delta == -1.f);
    }
}

static void slider_changed(AtkValue *obj, gdouble value, const char *text, int *calls) {
    CHECK(ATK_IS_VALUE(obj) && value == 42 && !strcmp(text, "42 percent"));
    ++*calls;
}

static void check_slider(uint64_t token, AtkObject *root) {
    SemanticEntry entry = {782, SUI_SLIDER, 0, 16, 16, 180, 24};
    SemanticRange range = {782, NAN, -10, 100, 1.5f};
    const char text[] = "Volume\0Multiple\0";
    const char resolved[] = "Volume\00042 percent\0";
    CHECK(sui_accessibility_publish_ranges(token, &entry, 1, text, sizeof text-1, 0,0,0,0, &range, 1));
    AtkObject *node = atk_object_ref_accessible_child(root, 0);
    CHECK(atk_object_get_role(node) == ATK_ROLE_SLIDER && ATK_IS_VALUE(node));
    AtkValue *v = ATK_VALUE(node);
    AtkAction *a = ATK_ACTION(node);
    AtkRange *bounds = atk_value_get_range(v);
    CHECK(bounds && atk_range_get_lower_limit(bounds) == -10 && atk_range_get_upper_limit(bounds) == 100);
    atk_range_free(bounds);
    CHECK(atk_value_get_increment(v) == 1.5);
    gdouble current;
    gchar *label = NULL;
    atk_value_get_value_and_text(v, &current, &label);
    CHECK(isnan(current) && !strcmp(label, "Multiple"));
    g_free(label);
    int changes = 0;
    g_signal_connect(v, "value-changed", G_CALLBACK(slider_changed), &changes);
    range.current = 42;
    CHECK(sui_accessibility_publish_ranges(token, &entry, 1, resolved, sizeof resolved-1, 0,0,0,0, &range, 1));
    CHECK(changes == 1 && atk_action_get_n_actions(a) == 2);
    CHECK(!strcmp(atk_action_get_name(a, 0), "increment") && !strcmp(atk_action_get_name(a, 1), "decrement"));
    CHECK(!atk_action_do_action(a, 2));
    for (int i = 0; i < 3; i++) {
        if (i < 2) CHECK(atk_action_do_action(a, i));
        else atk_value_set_value(v, 51.75);
        Message *m = g_queue_peek_tail(&queue);
        CHECK(m && m->packet.kind == ADJUST_RANGE && m->packet.key == entry.key && m->packet.window == token);
        CHECK(m->packet.delta == (i == 0 ? 1 : i == 1 ? -1 : 0) && m->packet.x == (i == 2 ? 51.75 : 0));
    }
    guint count = queue.length;
    atk_value_set_value(v, NAN);
    CHECK(queue.length == count);
    range.step = 0;
    CHECK(!sui_accessibility_publish_ranges(token, &entry, 1, resolved, sizeof resolved-1, 0,0,0,0, &range, 1));
    CHECK(atk_value_get_increment(v) == 1.5);
    range.step = 1.5f;
    entry.state = 2;
    CHECK(sui_accessibility_publish_ranges(token, &entry, 1, resolved, sizeof resolved-1, 0,0,0,0, &range, 1));
    CHECK(!atk_action_get_n_actions(a) && !atk_action_do_action(a, 0) && changes == 1);
    atk_value_set_value(v, 8);
    CHECK(queue.length == count);
    CHECK(sui_accessibility_publish(token, &entry, 1, resolved, sizeof resolved-1));
    CHECK(has_state(node, ATK_STATE_DEFUNCT));
    atk_value_set_value(v, 10);
    CHECK(!atk_action_do_action(a, 0) && queue.length == count);
    g_object_unref(node);
}

static void check_transfers(uint64_t token) {
    Window *w = lookup(token);
    char *uris[] = {"file://remote/tmp/not-local", "file:///tmp/a%20b?ignore",
                    "file:/tmp/one", "file:///tmp/%zz", "file://localhost/tmp/two%23#ignore", NULL};
    guint before = queue.length;
    CHECK(drop_uris(w, 17, 23, uris) && queue.length == before + 2);
    const char *paths[] = {"/tmp/two#", "/tmp/a b"};
    for (unsigned i = 0; i < 2; i++) {
        Message *m = g_queue_pop_tail(&queue);
        CHECK(m->packet.kind == DROP_PATH && m->packet.x == 17 && m->packet.y == 23);
        CHECK(m->length == strlen(paths[i]) && !memcmp(m->bytes, paths[i], m->length));
        g_free(m);
    }
    uris[1] = NULL;
    CHECK(!drop_uris(w, 17, 23, uris) && queue.length == before);
    CHECK(!sui_clipboard_write(0, "invalid", 7));

    // A private X selection exercises GTK conversion without touching the user's clipboard.
#ifdef GDK_WINDOWING_WAYLAND
    if (GDK_IS_WAYLAND_DISPLAY(gtk_widget_get_display(w->area))) return;
#endif
    GtkClipboard *cb = gtk_clipboard_get(gdk_atom_intern_static_string("_SALTY_TEST_TRANSFER"));
    char value[] = "a文";
    CHECK(offer_text(cb, value, sizeof value - 1));
    value[0] = 'b';
    CHECK(!offer_text(cb, "x\0y", 3));
    GtkSelectionData *data = gtk_clipboard_wait_for_contents(cb, gdk_atom_intern_static_string("UTF8_STRING"));
    CHECK(data && drop_selection(w, 9, 11, data));
    gtk_selection_data_free(data);
    gtk_clipboard_clear(cb);
    Message *m = g_queue_pop_tail(&queue);
    CHECK(m && m->packet.kind == DROP_TEXT && m->packet.x == 9 && m->packet.y == 11);
    CHECK(m->length == sizeof value - 1 && !memcmp(m->bytes, "a文", m->length));
    g_free(m);

    // Binary data is length delimited. A rejected write keeps the old offer.
    const uint64_t lengths[] = {10, 2, 9, 8, 9, 3};
    guchar mixed[] = "text/plainok" "text/html<b>o</b>" "image/pngA\0B";
    CHECK(offer_formats(cb, lengths, G_N_ELEMENTS(lengths), mixed, sizeof mixed - 1, 0));
    CHECK(!offer_formats(cb, lengths, G_N_ELEMENTS(lengths), mixed, sizeof mixed - 2, 0));
    memset(mixed, 0, sizeof mixed);
    const char *names[] = {"UTF8_STRING", "text/html", "image/png"};
    const char *values[] = {"ok", "<b>o</b>", "A\0B"};
    for (unsigned i = 0; i < G_N_ELEMENTS(names); ++i) {
        data = gtk_clipboard_wait_for_contents(cb, gdk_atom_intern_static_string(names[i]));
        CHECK(data && gtk_selection_data_get_length(data) == (int)lengths[2*i+1]);
        CHECK(!memcmp(gtk_selection_data_get_data(data), values[i], lengths[2*i+1]));
        gtk_selection_data_free(data);
    }
    gtk_clipboard_clear(cb);
}

int main(void) {
    uint64_t token = publish_picker();
    check_transfers(token);
    menu_input(token);
    AtkObject *parent = gtk_widget_get_accessible(lookup(token)->area);
    CHECK(atk_object_get_n_accessible_children(parent) == 5);
    AtkObject *children[5];
    for (int i = 0; i < 5; i++) {
        children[i] = atk_object_ref_accessible_child(parent, i);
        CHECK(children[i]);
        if (i >= 2) CHECK(atk_object_get_role(children[i]) == ATK_ROLE_LIST_ITEM);
    }
    CHECK(atk_object_get_role(children[0]) == ATK_ROLE_LIST);
    CHECK(has_state(children[0], ATK_STATE_EXPANDABLE) && has_state(children[0], ATK_STATE_EXPANDED));
    CHECK(atk_object_get_role(children[1]) == ATK_ROLE_ENTRY);
    CHECK(has_state(children[1], ATK_STATE_SINGLE_LINE) && has_state(children[1], ATK_STATE_EDITABLE));
    CHECK(has_state(children[1], ATK_STATE_FOCUSED));
    CHECK(has_state(children[2], ATK_STATE_SELECTED));
    CHECK(!has_state(children[3], ATK_STATE_SELECTED) && has_state(children[3], ATK_STATE_SELECTABLE));
    CHECK(g_strcmp0(atk_object_get_name(children[3]), "Checkbox") == 0);
    CHECK(!has_state(children[4], ATK_STATE_ENABLED));
    CHECK(atk_action_get_n_actions(ATK_ACTION(children[4])) == 0);
    CHECK(!atk_action_do_action(ATK_ACTION(children[4]), 0));
    CHECK(activations(token) == 0);
    CHECK(atk_action_get_n_actions(ATK_ACTION(children[3])) == 1);
    CHECK(atk_action_do_action(ATK_ACTION(children[3]), 0));
    CHECK(activations(token) == 1);
    collapse_picker(token);
    CHECK(atk_object_get_n_accessible_children(parent) == 1);
    CHECK(atk_object_get_role(children[0]) == ATK_ROLE_PUSH_BUTTON);
    CHECK(!has_state(children[0], ATK_STATE_EXPANDED));
    CHECK(has_state(children[3], ATK_STATE_DEFUNCT));
    CHECK(!atk_action_do_action(ATK_ACTION(children[3]), 0));
    CHECK(activations(token) == 1);
    for (int i = 0; i < 5; i++) g_object_unref(children[i]);
    publish_checkbox(token, 4);
    AtkObject *box = atk_object_ref_accessible_child(parent, 0);
    CHECK(box && atk_object_get_role(box) == ATK_ROLE_CHECK_BOX && has_state(box, ATK_STATE_CHECKED));
    unsigned changes = 0;
    g_signal_connect(box, "state-change::indeterminate", G_CALLBACK(mixed_changed), &changes);
    publish_checkbox(token, 64);
    publish_checkbox(token, 64);
    CHECK(changes == 1 && has_state(box, ATK_STATE_INDETERMINATE) && !has_state(box, ATK_STATE_CHECKED));
    publish_checkbox(token, 0);
    CHECK(changes == 2 && !has_state(box, ATK_STATE_INDETERMINATE) && !has_state(box, ATK_STATE_CHECKED));
    g_object_unref(box);
    PickerEntry mixed = {501, SUI_CHECK_MENU_ITEM, 64, 0, 0, 100, 20};
    const char all[] = "All\0\0";
    CHECK(sui_accessibility_publish(token, &mixed, 1, all, sizeof all - 1));
    AtkObject *item = atk_object_ref_accessible_child(parent, 0);
    CHECK(item && atk_object_get_role(item) == ATK_ROLE_CHECK_MENU_ITEM);
    CHECK(has_state(item, ATK_STATE_INDETERMINATE) && !has_state(item, ATK_STATE_CHECKED));
    CHECK(has_state(item, ATK_STATE_CHECKABLE));
    CHECK(atk_action_get_n_actions(ATK_ACTION(item)) == 1);
    CHECK(!strcmp(atk_action_get_name(ATK_ACTION(item), 0), "click"));
    g_object_unref(item);
    publish_choices(token);
    const AtkRole roles[] = {ATK_ROLE_GROUPING, ATK_ROLE_RADIO_BUTTON, ATK_ROLE_RADIO_BUTTON,
        ATK_ROLE_MENU, ATK_ROLE_MENU_ITEM, ATK_ROLE_CHECK_MENU_ITEM, ATK_ROLE_RADIO_MENU_ITEM,
        ATK_ROLE_COMBO_BOX, ATK_ROLE_MENU_BAR, ATK_ROLE_ENTRY, ATK_ROLE_LIST};
    CHECK(atk_object_get_n_accessible_children(parent) == 11);
    for (int i = 0; i < 11; ++i) {
        AtkObject *node = atk_object_ref_accessible_child(parent, i);
        CHECK(node && atk_object_get_role(node) == roles[i]);
        gboolean action = i == 1 || (i >= 4 && i <= 7);
        CHECK(atk_action_get_n_actions(ATK_ACTION(node)) == action);
        CHECK(has_state(node, ATK_STATE_FOCUSABLE) == (action || i == 9));
        CHECK(has_state(node, ATK_STATE_CHECKED) == (i == 1 || i == 5 || i == 6));
        CHECK(has_state(node, ATK_STATE_CHECKABLE) == (i == 1 || i == 2 || i == 5 || i == 6));
        CHECK(has_state(node, ATK_STATE_MULTISELECTABLE) == (i == 10));
        if (i == 9) {
            CHECK(has_state(node, ATK_STATE_MULTI_LINE) && has_state(node, ATK_STATE_READ_ONLY));
            CHECK(!has_state(node, ATK_STATE_SINGLE_LINE) && !has_state(node, ATK_STATE_EDITABLE));
        }
        if (i == 1) {
            CHECK(!strcmp(atk_object_get_description(node), "Daytime"));
            CHECK(atk_component_grab_focus(ATK_COMPONENT(node)));
            SuiEvent e = ((Message *)g_queue_peek_tail(&queue))->packet;
            CHECK(e.kind == FOCUS_IN && e.key == 502 && e.window == token);
            CHECK(atk_action_do_action(ATK_ACTION(node), 0) && activations(token) == 2);
            collapse_picker(token);
            CHECK(!atk_component_grab_focus(ATK_COMPONENT(node)) && !atk_action_do_action(ATK_ACTION(node), 0));
            publish_choices(token);
        }
        if (i == 2) CHECK(!atk_component_grab_focus(ATK_COMPONENT(node)) && !atk_action_do_action(ATK_ACTION(node), 0));
        g_object_unref(node);
    }
    publish_data_controls(token);
    const AtkRole data_roles[] = {ATK_ROLE_TABLE, ATK_ROLE_TABLE_ROW, ATK_ROLE_TABLE_COLUMN_HEADER,
        ATK_ROLE_TREE, ATK_ROLE_TREE_ITEM, ATK_ROLE_TREE_ITEM, ATK_ROLE_TABLE, ATK_ROLE_TABLE_CELL,
        ATK_ROLE_SPIN_BUTTON, ATK_ROLE_GROUPING, ATK_ROLE_TABLE_CELL, ATK_ROLE_TABLE_COLUMN_HEADER, ATK_ROLE_SPIN_BUTTON};
    CHECK(atk_object_get_n_accessible_children(parent) == 13);
    for (int i = 0; i < 13; ++i) {
        AtkObject *node = atk_object_ref_accessible_child(parent, i);
        CHECK(node && atk_object_get_role(node) == data_roles[i]);
        gboolean action = i == 1 || i == 2 || i == 4 || i == 7;
        CHECK(atk_action_get_n_actions(ATK_ACTION(node)) == action);
        CHECK(has_state(node, ATK_STATE_FOCUSABLE) == (action || i == 0 || i == 3 || i == 8 || i == 12));
        CHECK(has_state(node, ATK_STATE_SELECTABLE) == (i == 1 || i == 4 || i == 7));
        CHECK(has_state(node, ATK_STATE_SELECTED) == (i == 1 || i == 7));
        CHECK(has_state(node, ATK_STATE_EXPANDABLE) == (i == 4 || i == 5));
        CHECK(has_state(node, ATK_STATE_EXPANDED) == (i == 4));
        CHECK(has_state(node, ATK_STATE_MULTISELECTABLE) == (i == 0));
        CHECK(has_state(node, ATK_STATE_READ_ONLY) == (i == 11 || i == 12));
        if (i == 8) CHECK(!strcmp(atk_object_get_description(node), "13"));
        if (i == 5) CHECK(!atk_component_grab_focus(ATK_COMPONENT(node)) && !atk_action_do_action(ATK_ACTION(node), 0));
        g_object_unref(node);
    }
    AtkObject *day = atk_object_ref_accessible_child(parent, 7);
    CHECK(atk_action_do_action(ATK_ACTION(day), 0));
    SuiEvent activated = ((Message *)g_queue_peek_tail(&queue))->packet;
    CHECK(activated.kind == ACTIVATE && activated.key == 208 && activated.window == token);
    publish_choices(token);
    CHECK(has_state(day, ATK_STATE_DEFUNCT) && !atk_action_do_action(ATK_ACTION(day), 0));
    g_object_unref(day);
    check_insertions(token,parent);
    check_data_changes(token,parent);
    check_editor_text(token,parent);
    check_custom_actions(token,parent);
    // A narrow link exposes its complete name. Disable it while a client
    // retains the node and verify that neither focus nor activation survives.
    PickerEntry link_entry = {760, SUI_LINK, 0, 0, 0, 42, 20};
    const char link_name[] = "Read the guide\0\0";
    CHECK(sui_accessibility_publish(token, &link_entry, 1, link_name, sizeof link_name - 1));
    AtkObject *link_node = atk_object_ref_accessible_child(parent, 0);
    CHECK(link_node && atk_object_get_role(link_node) == ATK_ROLE_LINK);
    CHECK(!strcmp(atk_object_get_name(link_node), "Read the guide"));
    CHECK(has_state(link_node, ATK_STATE_FOCUSABLE) && atk_action_get_n_actions(ATK_ACTION(link_node)) == 1);
    CHECK(atk_action_do_action(ATK_ACTION(link_node), 0));
    activated = ((Message *)g_queue_peek_tail(&queue))->packet;
    CHECK(activated.kind == ACTIVATE && activated.key == link_entry.key && activated.window == token);
    link_entry.state = 2;
    CHECK(sui_accessibility_publish(token, &link_entry, 1, link_name, sizeof link_name - 1));
    CHECK(!has_state(link_node, ATK_STATE_FOCUSABLE) && !atk_component_grab_focus(ATK_COMPONENT(link_node)));
    CHECK(!atk_action_get_n_actions(ATK_ACTION(link_node)) && !atk_action_do_action(ATK_ACTION(link_node), 0));
    g_object_unref(link_node);
    publish_dialogs(token);
    CHECK(atk_object_get_n_accessible_children(parent) == 2);
    for (int i = 0; i < 2; ++i) {
        AtkObject *dialog = atk_object_ref_accessible_child(parent, i);
        CHECK(dialog && atk_object_get_role(dialog) == (i ? ATK_ROLE_ALERT : ATK_ROLE_DIALOG));
        CHECK(!strcmp(atk_object_get_name(dialog), i ? "Discard changes?" : "Tools"));
        CHECK(!has_state(dialog, ATK_STATE_FOCUSABLE) && !atk_component_grab_focus(ATK_COMPONENT(dialog)));
        CHECK(!atk_action_get_n_actions(ATK_ACTION(dialog)) && !atk_action_do_action(ATK_ACTION(dialog), 0));
        g_object_unref(dialog);
    }
    publish_switch(token, 4);
    AtkObject *toggle = atk_object_ref_accessible_child(parent, 0);
#if ATK_CHECK_VERSION(2,56,0)
    CHECK(toggle && atk_object_get_role(toggle) == ATK_ROLE_SWITCH);
#else
    CHECK(toggle && atk_object_get_role(toggle) == ATK_ROLE_TOGGLE_BUTTON);
#endif
    CHECK(has_state(toggle, ATK_STATE_CHECKED) && !has_state(toggle, ATK_STATE_INDETERMINATE));
    CHECK(has_state(toggle, ATK_STATE_FOCUSABLE) && atk_action_get_n_actions(ATK_ACTION(toggle)) == 1);
    CHECK(atk_action_do_action(ATK_ACTION(toggle), 0));
    activated = ((Message *)g_queue_peek_tail(&queue))->packet;
    CHECK(activated.kind == ACTIVATE && activated.key == 20 && activated.window == token);
    publish_switch(token, 2);
    CHECK(!has_state(toggle, ATK_STATE_CHECKED) && !has_state(toggle, ATK_STATE_FOCUSABLE));
    CHECK(!atk_action_do_action(ATK_ACTION(toggle), 0));
    g_object_unref(toggle);
    SemanticEntry command = {700, SUI_MENU_ITEM, SUI_OFFSCREEN, 8, 92, 140, 0};
    const char save[] = "Save\0\0";
    CHECK(sui_accessibility_publish(token, &command, 1, save, sizeof save - 1));
    AtkObject *offscreen = atk_object_ref_accessible_child(parent, 0);
    CHECK(offscreen && !strcmp(atk_object_get_name(offscreen), "Save"));
    CHECK(has_state(offscreen, ATK_STATE_VISIBLE) && !has_state(offscreen, ATK_STATE_SHOWING));
    CHECK(!atk_action_do_action(ATK_ACTION(offscreen), 0) && !atk_component_grab_focus(ATK_COMPONENT(offscreen)));
    command.height = 12;
    command.state = 0;
    CHECK(sui_accessibility_publish(token, &command, 1, save, sizeof save - 1));
    CHECK(has_state(offscreen, ATK_STATE_SHOWING) && atk_action_get_n_actions(ATK_ACTION(offscreen)) == 1);
    g_object_unref(offscreen);
    publish_tabs(token);
    const AtkRole tab_roles[] = {ATK_ROLE_PAGE_TAB_LIST, ATK_ROLE_PAGE_TAB, ATK_ROLE_PAGE_TAB,
                                 ATK_ROLE_PANEL, ATK_ROLE_TOOL_BAR};
    CHECK(atk_object_get_n_accessible_children(parent) == 5);
    for (int i = 0; i < 5; ++i) {
        AtkObject *node = atk_object_ref_accessible_child(parent, i);
        CHECK(node && atk_object_get_role(node) == tab_roles[i]);
        if (i == 4) CHECK(!strcmp(atk_object_get_name(node), "Document actions"));
        CHECK(has_state(node, ATK_STATE_FOCUSABLE) == (i == 1));
        CHECK(has_state(node, ATK_STATE_SELECTABLE) == (i == 1));
        CHECK(has_state(node, ATK_STATE_SELECTED) == (i == 1));
        CHECK(atk_action_do_action(ATK_ACTION(node), 0) == (i == 1));
        g_object_unref(node);
    }
    activated = ((Message *)g_queue_peek_tail(&queue))->packet;
    CHECK(activated.kind == ACTIVATE && activated.key == 301 && activated.window == token);
#if ATK_CHECK_VERSION(2,50,0)
    int announcements = 0;
    g_signal_connect(parent, "notification", G_CALLBACK(notification), &announcements);
#endif
    publish_notifications(token, 0);
    const AtkRole notification_roles[] = {ATK_ROLE_LANDMARK, ATK_ROLE_STATUSBAR, ATK_ROLE_ALERT};
    for (int i = 0; i < 3; ++i) {
        AtkObject *node = atk_object_ref_accessible_child(parent, i);
        CHECK(node && atk_object_get_role(node) == notification_roles[i]);
        CHECK(!has_state(node, ATK_STATE_FOCUSABLE) && !atk_action_get_n_actions(ATK_ACTION(node)));
        g_object_unref(node);
    }
    publish_notifications(token, 0);
    publish_notifications(token, 1);
#if ATK_CHECK_VERSION(2,50,0)
    CHECK(announcements == 3);
#endif
    // Reuse one node as a determinate indicator, then clear its stale value.
    PickerEntry progress = {600, 38, 0, 10, 24, 150, 8};
    const char loading[] = "Transfer\0" "63%\0";
    const char waiting[] = "Transfer\0\0";
    CHECK(sui_accessibility_publish(token, &progress, 1, loading, sizeof loading - 1));
    AtkObject *bar = atk_object_ref_accessible_child(parent, 0);
    CHECK(bar && atk_object_get_role(bar) == ATK_ROLE_PROGRESS_BAR);
    CHECK(!strcmp(atk_object_get_name(bar), "Transfer") && !strcmp(atk_object_get_description(bar), "63%"));
    CHECK(!has_state(bar, ATK_STATE_FOCUSABLE) && !atk_component_grab_focus(ATK_COMPONENT(bar)));
    CHECK(!atk_action_get_n_actions(ATK_ACTION(bar)) && !atk_action_do_action(ATK_ACTION(bar), 0));
    CHECK(!has_state(bar, ATK_STATE_INDETERMINATE));
    unsigned range_changes = 0, moved = 0;
    g_signal_connect(bar, "state-change::indeterminate", G_CALLBACK(mixed_changed), &range_changes);
    g_signal_connect(bar, "bounds-changed", G_CALLBACK(bounds_changed), &moved);
    progress.state = SUI_INDETERMINATE | 2;
    progress.x = 13.75f;
    const char indexing[] = "Transfer\0Indexing\0";
    CHECK(sui_accessibility_publish(token, &progress, 1, indexing, sizeof indexing - 1));
    CHECK(has_state(bar, ATK_STATE_INDETERMINATE) && !has_state(bar, ATK_STATE_ENABLED));
    CHECK(!strcmp(atk_object_get_description(bar), "Indexing"));
    gint bx, by, bw, bh;
    atk_component_get_extents(ATK_COMPONENT(bar), &bx, &by, &bw, &bh, ATK_XY_WINDOW);
    CHECK(bx == 13 && by == 24 && bw == 150 && bh == 8);
    CHECK(sui_accessibility_publish(token, &progress, 1, waiting, sizeof waiting - 1));
    CHECK(!strcmp(atk_object_get_description(bar), ""));
    CHECK(range_changes == 1 && moved == 1);
    progress.state = 0;
    CHECK(sui_accessibility_publish(token, &progress, 1, loading, sizeof loading - 1));
    CHECK(!has_state(bar, ATK_STATE_INDETERMINATE) && range_changes == 2 && moved == 1);
    const PickerEntry details[] = {
        {610, 39, 0, 0, 0, 200, 41}, {611, 40, 0, 0, 41, 200, 41},
        {612, 41, 0, 0, 41, 90, 41}, {613, 42, 0, 90, 41, 110, 41}
    };
    const char detail_labels[] = "Saved\0\0Details\0\0Folder\0\0Shared\0\0";
    CHECK(sui_accessibility_publish(token, details, 4, detail_labels, sizeof detail_labels - 1));
    CHECK(has_state(bar, ATK_STATE_DEFUNCT));
    atk_component_get_extents(ATK_COMPONENT(bar), &bx, &by, &bw, &bh, ATK_XY_SCREEN);
    CHECK(bx == -1 && by == -1 && bw == -1 && bh == -1);
    g_object_unref(bar);
    const char *detail_names[] = {"Saved", "Details", "Folder", "Shared"};
    const AtkRole detail_roles[] = {ATK_ROLE_COMMENT, ATK_ROLE_DESCRIPTION_LIST,
        ATK_ROLE_DESCRIPTION_TERM, ATK_ROLE_DESCRIPTION_VALUE};
    for (int i = 0; i < 4; ++i) {
        AtkObject *node = atk_object_ref_accessible_child(parent, i);
        CHECK(node && atk_object_get_role(node) == detail_roles[i]);
        CHECK(!strcmp(atk_object_get_name(node), detail_names[i]));
        CHECK(!has_state(node, ATK_STATE_FOCUSABLE) && !atk_action_get_n_actions(ATK_ACTION(node)));
        g_object_unref(node);
    }
#if ATK_CHECK_VERSION(2,50,0)
    CHECK(announcements == 3);
#endif
    check_slider(token, parent);
    CHECK(!lookup(token)->placement_idle);
    check_action_close(token, parent);
    // A stale activation must neither revive the picker nor show a hidden peer.
    uint64_t peer = sui_open_config("Peer", 4, 240, 200, 16);
    CHECK(peer && peer != token && lookup(peer));
    GtkWidget *peer_window = lookup(peer)->win;
    guint pending = lookup(peer)->placement_idle;
    if (g_str_equal(G_OBJECT_TYPE_NAME(gtk_widget_get_display(peer_window)), "GdkX11Display")) {
        CHECK(pending && g_main_context_find_source_by_id(NULL, pending));
        queue_placement(lookup(peer));
        CHECK(lookup(peer)->placement_idle == pending);
    } else {
        CHECK(!pending);
    }
    gtk_widget_hide(peer_window);
    sui_window_action(token, 5);
    sui_window_action(peer, 5);
    CHECK(!lookup(token) && !gtk_widget_get_visible(peer_window));
    sui_close(peer);
    if (pending) CHECK(!g_main_context_find_source_by_id(NULL, pending));
    sui_stop();
    puts("PASS ATK choices, focus and stale actions, menus, editor text and selection, mixed checkboxes, dialogs, switches, notifications, progress and slider ranges");
    return 0;
}
