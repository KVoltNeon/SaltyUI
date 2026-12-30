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

static void check_editor_text(uint64_t token, AtkObject *parent) {
    PickerEntry row = {771, SUI_EDITOR, 1 | 128, 0, 0, 180, 44};
    const char value[] = "Body\0Aé🙂 e\u0301\nNext\0";
    CHECK(sui_accessibility_publish_editor(token,&row,1,value,sizeof value-1,771,7,1,42));
    AtkObject *node = atk_object_ref_accessible_child(parent,0);
    CHECK(ATK_IS_TEXT(node) && !ATK_IS_EDITABLE_TEXT(node));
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

int main(void) {
    uint64_t token = publish_picker();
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
    const char pending[] = "Transfer\0Indexing\0";
    CHECK(sui_accessibility_publish(token, &progress, 1, pending, sizeof pending - 1));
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
    sui_stop();
    puts("PASS ATK choices, focus and stale actions, menus, editor text and selection, mixed checkboxes, dialogs, switches, notifications and progress");
    return 0;
}
