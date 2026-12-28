// Test-only single translation unit for access to the real drawing area and queue.
#include "../../native/desktop_linux.c"
typedef Semantic PickerEntry;
#include "picker_fixture.h"

static gboolean has_state(AtkObject *obj, AtkStateType state) {
    AtkStateSet *set = atk_object_ref_state_set(obj);
    gboolean result = atk_state_set_contains_state(set, state);
    g_object_unref(set);
    return result;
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

int main(void) {
    uint64_t token = publish_picker();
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
    sui_stop();
    puts("PASS ATK picker roles, state, activation and stale action rejection");
    return 0;
}
