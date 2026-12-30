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

static void control_click(SuiView *view, BOOL controlAtPress) {
    for (unsigned release = 0; release < 2; ++release) {
        NSEventModifierFlags flag = release != controlAtPress ? NSEventModifierFlagControl : 0;
        NSEvent *event = [NSEvent mouseEventWithType:release ? NSEventTypeLeftMouseUp : NSEventTypeLeftMouseDown
            location:NSMakePoint(12, 12) modifierFlags:flag timestamp:0 windowNumber:view.window.windowNumber
            context:nil eventNumber:1 clickCount:1 pressure:1.0];
        if (release) [view mouseUp:event];
        else [view mouseDown:event];
        SuiEvent packet = queue.lastObject.packet;
        CHECK(packet.window == view.token && packet.key == (controlAtPress ? 2 : 1));
        CHECK(packet.kind == (release ? POINTER_UP : POINTER_DOWN));
    }
}

int main(void) {
    @autoreleasepool {
        uint64_t token = publish_picker();
        SuiView *view = viewFor(token);
        control_click(view, YES);
        control_click(view, NO);
        NSArray<SuiNode *> *children = [view accessibilityChildren];
        CHECK(children.count == 5);
        CHECK([children[0].accessibilityRole isEqualToString:NSAccessibilityListRole]);
        CHECK(children[0].isAccessibilityExpanded);
        CHECK([children[1].accessibilityRole isEqualToString:NSAccessibilityTextFieldRole]);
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
        publish_checkbox(token, 4);
        SuiNode *box = [view accessibilityChildren][0];
        CHECK([box.accessibilityRole isEqualToString:NSAccessibilityCheckBoxRole]);
        CHECK([box.accessibilityValue isEqual:@1]);
        publish_checkbox(token, 64);
        CHECK([box.accessibilityValue isEqual:@2]);
        publish_checkbox(token, 0);
        CHECK([box.accessibilityValue isEqual:@0]);
        publish_choices(token);
        children = [view accessibilityChildren];
        CHECK(children.count == 11);
        CHECK([children[0].accessibilityRole isEqualToString:NSAccessibilityRadioGroupRole]);
        CHECK([children[1].accessibilityRole isEqualToString:NSAccessibilityRadioButtonRole]);
        CHECK([children[1].accessibilityValue isEqual:@1] && [children[1] accessibilityPerformPress]);
        CHECK(![children[2] accessibilityPerformPress] && activations(token) == 2);
        CHECK([children[3].accessibilityRole isEqualToString:NSAccessibilityMenuRole]);
        for (NSUInteger i = 4; i <= 6; i++) {
            CHECK([children[i].accessibilityRole isEqualToString:NSAccessibilityMenuItemRole]);
            if (i != 4) CHECK([children[i].accessibilityValue isEqual:@1]);
        }
        CHECK([children[7].accessibilityRole isEqualToString:NSAccessibilityComboBoxRole]);
        CHECK([children[8].accessibilityRole isEqualToString:NSAccessibilityMenuBarRole]);
        CHECK([children[9].accessibilityRole isEqualToString:NSAccessibilityTextAreaRole]);
        CHECK([children[9].accessibilityValue isEqualToString:@"A\nB"]);
        CHECK([children[10].accessibilityRole isEqualToString:NSAccessibilityListRole]);
        publish_data_controls(token);
        children = [view accessibilityChildren];
        CHECK(children.count == 13);
        NSArray *roles = @[NSAccessibilityTableRole, NSAccessibilityRowRole, NSAccessibilityButtonRole,
            NSAccessibilityOutlineRole, NSAccessibilityRowRole, NSAccessibilityRowRole, NSAccessibilityTableRole,
            NSAccessibilityCellRole, NSAccessibilityIncrementorRole, NSAccessibilityGroupRole, NSAccessibilityCellRole,
            NSAccessibilityColumnRole, NSAccessibilityIncrementorRole];
        for (NSUInteger i = 0; i < roles.count; ++i) {
            CHECK([children[i].accessibilityRole isEqualToString:roles[i]]);
            CHECK(children[i].isAccessibilitySelected == (i == 1 || i == 7));
        }
        CHECK(children[4].isAccessibilityExpanded && !children[5].isAccessibilityExpanded);
        CHECK(![children[5] accessibilityPerformPress] && ![children[8] accessibilityPerformPress]);
        CHECK(![children[11] accessibilityPerformPress] && ![children[12] accessibilityPerformPress]);
        CHECK([children[8].accessibilityValue isEqualToString:@"13"]);
        SuiNode *day = children[7];
        CHECK([day accessibilityPerformPress]);
        publish_choices(token);
        CHECK(![day accessibilityPerformPress]);
        publish_dialogs(token);
        children = [view accessibilityChildren];
        CHECK(children.count == 2);
        for (SuiNode *child in children) {
            CHECK([child.accessibilityRole isEqualToString:NSAccessibilityWindowRole]);
            CHECK([child.accessibilitySubrole isEqualToString:NSAccessibilityDialogSubrole]);
            CHECK(![child accessibilityPerformPress]);
        }
        CHECK([children[1].accessibilityLabel isEqualToString:@"Discard changes?"]);
        publish_switch(token, 4);
        children = [view accessibilityChildren];
        CHECK(children.count == 1 && [children[0].accessibilityRole isEqualToString:NSAccessibilityCheckBoxRole]);
        CHECK([children[0].accessibilitySubrole isEqualToString:NSAccessibilitySwitchSubrole]);
        CHECK([children[0].accessibilityValue isEqual:@1] && [children[0] accessibilityPerformPress]);
        publish_switch(token, 2);
        CHECK([children[0].accessibilityValue isEqual:@0] && ![children[0] accessibilityPerformPress]);
        collapse_picker(token);
        children = [view accessibilityChildren];
        CHECK(children.count == 1 && !children[0].accessibilitySubrole);
        publish_tabs(token);
        children = [view accessibilityChildren];
        CHECK(children.count == 5 && [children[0].accessibilityRole isEqualToString:NSAccessibilityTabGroupRole]);
        CHECK([children[1].accessibilityRole isEqualToString:NSAccessibilityRadioButtonRole]);
        CHECK([children[1].accessibilityValue isEqual:@1] && [children[1] accessibilityPerformPress]);
        CHECK([children[2].accessibilityValue isEqual:@0] && ![children[2] accessibilityPerformPress]);
        CHECK(![children[0] accessibilityPerformPress] && ![children[3] accessibilityPerformPress]);
        CHECK([children[4].accessibilityRole isEqualToString:NSAccessibilityToolbarRole]);
        CHECK(![children[4] accessibilityPerformPress]);
        publish_notifications(token, 0);
        children = [view accessibilityChildren];
        CHECK(children.count == 3 && [children[0].accessibilityRole isEqualToString:NSAccessibilityGroupRole]);
        for (NSUInteger i = 1; i < 3; ++i) {
            CHECK([children[i].accessibilityRole isEqualToString:NSAccessibilityStaticTextRole]);
            CHECK(![children[i] accessibilityPerformPress]);
        }
        publish_notifications(token, 1);
        CHECK([children[1].accessibilityValue isEqual:@"Version 2"]);
        const PickerEntry progress = {600, SUI_PROGRESS_BAR, 0, 10, 24, 150, 8};
        const char label[] = "Transfer\0" "63%\0";
        CHECK(sui_accessibility_publish(token, &progress, 1, label, sizeof label - 1));
        children = [view accessibilityChildren];
        CHECK(children.count == 1 && [children[0].accessibilityRole isEqualToString:NSAccessibilityProgressIndicatorRole]);
        CHECK([children[0].accessibilityValue isEqual:@"63%"] && ![children[0] accessibilityPerformPress]);
        sui_stop();
        puts("PASS AppKit picker roles, state, activation, stale action rejection, mixed checkboxes, dialogs and switches");
    }
    return 0;
}
