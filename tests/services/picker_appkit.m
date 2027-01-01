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
        CHECK(packet.modifiers == (flag ? 2 : 0));
    }
}

// Construct local events without posting to the system event stream.
static void auxiliary_drag(SuiView *view, CGMouseButton button, uint64_t key) {
    const CGEventType types[] = {kCGEventOtherMouseDown, kCGEventOtherMouseDragged, kCGEventOtherMouseUp};
    const uint32_t kinds[] = {POINTER_DOWN, POINTER_MOVE, POINTER_UP};
    for (unsigned i = 0; i < 3; ++i) {
        CGEventRef raw = CGEventCreateMouseEvent(NULL, types[i], CGPointMake(12 + i, 12), button);
        CHECK(raw);
        CGEventSetFlags(raw, i == 1 ? kCGEventFlagMaskShift | kCGEventFlagMaskAlternate : 0);
        NSEvent *event = [NSEvent eventWithCGEvent:raw];
        CFRelease(raw);
        CHECK(event && event.buttonNumber == button);
        if (i == 0) [view otherMouseDown:event];
        else if (i == 1) [view otherMouseDragged:event];
        else [view otherMouseUp:event];
        SuiEvent packet = queue.lastObject.packet;
        CHECK(packet.window == view.token && packet.kind == kinds[i]);
        CHECK(packet.key == (i == 1 ? 0 : key));
        CHECK(packet.modifiers == (i == 1 ? 5 : 0));
    }
}

static void modified_key(SuiView *view) {
    for (unsigned release = 0; release < 2; ++release) {
        NSEvent *event = [NSEvent keyEventWithType:release ? NSEventTypeKeyUp : NSEventTypeKeyDown
            location:NSZeroPoint modifierFlags:release ? 0 : NSEventModifierFlagCommand | NSEventModifierFlagShift
            timestamp:0 windowNumber:view.window.windowNumber context:nil characters:@"K"
            charactersIgnoringModifiers:@"K" isARepeat:!release keyCode:40];
        if (release) [view keyUp:event];
        else [view keyDown:event];
        SuiEvent packet = queue.lastObject.packet;
        CHECK(packet.window == view.token && packet.key == 'K');
        CHECK(packet.kind == (release ? KEY_UP : KEY_DOWN));
        CHECK(packet.modifiers == (release ? 0 : 3));
        CHECK(packet.delta == (release ? 0 : 1));
    }
}

static void text_insertion(SuiView *view) {
    NSRange none = NSMakeRange(NSNotFound, 0);
    [view setMarkedText:@"候補" selectedRange:NSMakeRange(2, 0) replacementRange:none];
    NSUInteger before = queue.count;
    for (NSString *command in @[@"\r\n", @"  \n", @"a\tb", @"a\177", @"\302\237"]) {
        [view insertText:command replacementRange:none];
        CHECK(view.hasMarkedText && queue.count == before);
    }
    NSString *commit = @"候補\r\nnext";
    [view insertText:commit replacementRange:none];
    CHECK(!view.hasMarkedText && queue.count == before + 2);
    CHECK(queue[before].packet.kind == COMPOSING && !queue[before].payload.length);
    CHECK(queue.lastObject.packet.kind == TEXT_INPUT);
    CHECK([queue.lastObject.payload isEqualToData:[commit dataUsingEncoding:NSUTF8StringEncoding]]);
    [view insertText:@" " replacementRange:none];
    CHECK(queue.count == before + 3 && queue.lastObject.packet.kind == TEXT_INPUT);
    [view setMarkedText:@"確定" selectedRange:NSMakeRange(2, 0) replacementRange:none];
    before = queue.count;
    [view unmarkText];
    [view unmarkText];
    CHECK(queue.count == before + 2 && !view.hasMarkedText);
    CHECK(queue[before].packet.kind == COMPOSING && !queue[before].payload.length);
    CHECK(queue.lastObject.packet.kind == TEXT_INPUT);
    CHECK([queue.lastObject.payload isEqualToData:[@"確定" dataUsingEncoding:NSUTF8StringEncoding]]);
    [view setMarkedText:@"取消" selectedRange:NSMakeRange(2, 0) replacementRange:none];
    before = queue.count;
    [view doCommandBySelector:@selector(cancelOperation:)];
    CHECK(queue.count == before + 1 && !view.hasMarkedText);
    CHECK(queue.lastObject.packet.kind == COMPOSING && !queue.lastObject.payload.length);
}

static void drop_payloads(SuiView *view) {
    NSPasteboard *board = [NSPasteboard pasteboardWithUniqueName];
    NSPoint p = NSMakePoint(12, 9);
    CHECK(![view receiveDrop:board atPoint:p]);
    CHECK([board setString:@"文" forType:NSPasteboardTypeString]);
    CHECK([view receiveDrop:board atPoint:p]);
    SuiMessage *m = queue.lastObject;
    CHECK(m.packet.kind == DROP_TEXT && m.packet.x == 12 && m.packet.y == 9);
    CHECK([m.payload isEqualToData:[@"文" dataUsingEncoding:NSUTF8StringEncoding]]);
    [queue removeLastObject];
    [board clearContents];
    NSPasteboardItem *item = [NSPasteboardItem new];
    CHECK([item setString:@"file:///tmp/one%20two" forType:NSPasteboardTypeFileURL]);
    CHECK([item setString:@"fallback" forType:NSPasteboardTypeString]);
    CHECK([board writeObjects:@[item]]);
    NSUInteger before = queue.count;
    CHECK([view receiveDrop:board atPoint:p] && queue.count == before + 1);
    m = queue.lastObject;
    CHECK(m.packet.kind == DROP_PATH && [m.payload isEqualToData:[@"/tmp/one two" dataUsingEncoding:NSUTF8StringEncoding]]);
    [queue removeLastObject];
    [board releaseGlobally];
}

// Ordering, activation and Dock transitions can finish on a later event.
// Exercise the actual app pump, then check the requested state as usual.
static void awaitWindow(BOOL (^ready)(void)) {
    NSDate *deadline = [NSDate dateWithTimeIntervalSinceNow:3.0];
    while (!ready() && deadline.timeIntervalSinceNow > 0) {
        SuiEvent event;
        CHECK(sui_next(&event, 10));
        if (event.kind != IDLE) sui_take(NULL, 0);
    }
}

int main(void) {
    @autoreleasepool {
        uint64_t token = publish_picker();
        CHECK(!pendingLaunchActivation);
        SuiView *view = viewFor(token);
        drop_payloads(view);
        control_click(view, YES);
        control_click(view, NO);
        auxiliary_drag(view, 2, 3);
        auxiliary_drag(view, 3, 8);
        auxiliary_drag(view, 4, 9);
        modified_key(view);
        text_insertion(view);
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
        NSWindow *window = view.window;
        uint64_t peer = sui_open("Focus peer", 10, 240, 140);
        CHECK(peer && peer != token);
        awaitWindow(^BOOL{ return NSApp.active && NSApp.keyWindow == windows[@(peer)]; });
        if (NSApp.active) {
            CHECK(NSApp.keyWindow == windows[@(peer)]);
            sui_window_action(token, 5);
            awaitWindow(^BOOL{ return NSApp.keyWindow == window && window.firstResponder == view; });
            CHECK(NSApp.keyWindow == window && window.firstResponder == view);
        } else {
            puts("SKIP key window transfer while AppKit is inactive");
        }
        sui_close(peer);
        sui_window_action(token, 1);
        awaitWindow(^BOOL{ return window.miniaturized; });
        CHECK(window.miniaturized);
        sui_window_action(token, 5);
        awaitWindow(^BOOL{ return !window.miniaturized && window.visible; });
        CHECK(!window.miniaturized && window.visible);
        [window orderOut:nil];
        sui_window_action(token, 5);
        CHECK(!window.visible);
        sui_close(token);
        sui_window_action(token, 5);
        CHECK(!windows[@(token)]);
        CHECK(!pendingLaunchActivation);
        sui_stop();
        puts("PASS AppKit picker roles, state, activation, stale action rejection, mixed checkboxes, dialogs and switches");
    }
    return 0;
}
