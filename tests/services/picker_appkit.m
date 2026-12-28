// Test-only single translation unit for access to the real drawing view and queue.
#import "../../native/desktop_mac.m"
typedef SemanticEntry PickerEntry;
#include "picker_fixture.h"

static unsigned activations(uint64_t token) {
    unsigned count = 0;
    for (SuiMessage *message in queue) {
        SuiEvent event = message.packet;
        if (event.kind != ACTIVATE) continue;
        CHECK(event.window == token && event.key == 502);
        ++count;
    }
    return count;
}

int main(void) {
    @autoreleasepool {
        uint64_t token = publish_picker();
        SuiView *view = viewFor(token);
        NSArray<SuiNode *> *children = [view accessibilityChildren];
        CHECK(children.count == 5);
        CHECK([children[0].accessibilityRole isEqualToString:NSAccessibilityListRole]);
        CHECK(children[0].isAccessibilityExpanded);
        CHECK([children[1].accessibilityRole isEqualToString:NSAccessibilityTextAreaRole]);
        CHECK(children[1].isAccessibilityFocused);
        for (NSUInteger i = 2; i < 5; i++) {
            CHECK([children[i].accessibilityRole isEqualToString:NSAccessibilityRowRole]);
        }
        CHECK(children[2].isAccessibilitySelected && !children[3].isAccessibilitySelected);
        CHECK([children[3].accessibilityLabel isEqualToString:@"Checkbox"]);
        CHECK(!children[4].isAccessibilityEnabled);
        CHECK(![children[4] accessibilityPerformPress]);
        CHECK(activations(token) == 0);
        SuiNode *enabled = children[3];
        CHECK(enabled.isAccessibilityEnabled && [enabled accessibilityPerformPress]);
        CHECK(activations(token) == 1);
        collapse_picker(token);
        CHECK(view.accessibilityChildren.count == 1);
        CHECK([children[0].accessibilityRole isEqualToString:NSAccessibilityButtonRole]);
        CHECK(!children[0].isAccessibilityExpanded);
        CHECK(![enabled accessibilityPerformPress]);
        CHECK(activations(token) == 1);
        sui_stop();
        puts("PASS AppKit picker roles, state, activation and stale action rejection");
    }
    return 0;
}
