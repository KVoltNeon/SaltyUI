#import <Cocoa/Cocoa.h>
#import <CoreText/CoreText.h>
#import <QuartzCore/QuartzCore.h>
#include <math.h>
#include <string.h>
#include "window.h"

#if !__has_feature(objc_arc)
#error SaltyUI requires -fobjc-arc
#endif

_Static_assert(sizeof(SuiEvent) == 48, "Packet ABI");

@interface SuiMessage : NSObject
@property(nonatomic) SuiEvent packet;
@property(nonatomic, copy) NSData *payload;
@end
@implementation SuiMessage
@end

@interface SuiView : NSView <NSWindowDelegate, NSTextInputClient, NSDraggingDestination>
@property(nonatomic) uint64_t token;
@property(nonatomic) NSPoint caret;
@property(nonatomic, copy) NSString *marked;
@property(nonatomic) NSRange markedSelection;
@property(nonatomic) BOOL controlClick;
- (void)clearMarkedText;
@property(nonatomic, strong) NSTrackingArea *tracker;
@property(nonatomic, strong) CALayer *surface;
@property(nonatomic) CGContextRef drawing;
@property(nonatomic, strong) NSCache<NSString *, NSImage *> *pictures;
@property(nonatomic) NSUInteger clipDepth;
@property(nonatomic, copy) NSDictionary<NSNumber *, NSAccessibilityElement *> *nodes;
@property(nonatomic) uint64_t focusKey;
@property(nonatomic) NSInteger selectedItem;
@end

// Owned by the main thread. Window delegates enqueue packets and never call BLOOD.
static NSMutableDictionary<NSNumber *, NSWindow *> *windows;
static NSMutableArray<SuiMessage *> *queue;
static uint64_t nextToken;
static BOOL waiting;
static BOOL pendingLaunchActivation;

// Rune defers launch activation until a window has actually been ordered in.
// Only launch may fall back to ignoring other apps after cooperative activation.
static void activateForFocus(void) {
    BOOL launch = pendingLaunchActivation;
    pendingLaunchActivation = NO;
    if (launch && NSApp.active) return;
    if (@available(macOS 14.0, *)) [NSApp activate];
    else if (!launch) [NSApp activateIgnoringOtherApps:NO];
    if (launch && !NSApp.active) [NSApp activateIgnoringOtherApps:YES];
}

static SuiView *viewFor(uint64_t token) {
    return (SuiView *)windows[@(token)].contentView;
}

static NSString *decode(const char *bytes, size_t len) {
    if (!len) return @"";
    if (!bytes) return nil;
    return [[NSString alloc] initWithBytes:bytes length:len encoding:NSUTF8StringEncoding];
}

static uint64_t copyText(NSString *string, char *out, size_t capacity) {
    NSData *bytes = [string dataUsingEncoding:NSUTF8StringEncoding];
    if (out && bytes.length && bytes.length <= capacity) memcpy(out, bytes.bytes, bytes.length);
    return bytes.length;
}

static uint32_t modifiers(NSEventModifierFlags f) {
    return ((f & NSEventModifierFlagShift) ? 1 : 0) |
           ((f & (NSEventModifierFlagControl | NSEventModifierFlagCommand)) ? 2 : 0) |
           ((f & NSEventModifierFlagOption) ? 4 : 0);
}

static void enqueueWithFlags(SuiView *view, uint32_t kind, uint64_t key, NSPoint point,
                             float delta, NSString *text, NSEventModifierFlags flags) {
    if (!view || !view.token || !view.window) return;
    NSSize size = view.bounds.size;
    SuiEvent packet = {view.token, key, kind, modifiers(flags),
                       point.x, point.y, size.width, size.height,
                       view.window.backingScaleFactor, delta};
    SuiMessage *tail = queue.lastObject;
    if ((kind == POINTER_MOVE || kind == PAINT_FRAME) &&
        tail.packet.window == packet.window && tail.packet.kind == kind) {
        tail.packet = packet;
        return;
    }
    SuiMessage *message = [SuiMessage new];
    message.packet = packet;
    message.payload = [text dataUsingEncoding:NSUTF8StringEncoding];
    if (message.payload.length >= UINT32_MAX) return;
    [queue addObject:message];
    // Delegate calls from timers and accessibility can occur inside nextEvent.
    if (waiting && queue.count == 1) {
        NSEvent *wake = [NSEvent otherEventWithType:NSEventTypeApplicationDefined
                                           location:NSZeroPoint modifierFlags:0 timestamp:0
                                       windowNumber:0 context:nil subtype:0 data1:0 data2:0];
        [NSApp postEvent:wake atStart:YES];
    }
}

// Delegate callbacks without an originating input event use the current flags.
// Pointer and keyboard callbacks preserve the snapshot taken at event creation.
static void enqueue(SuiView *view, uint32_t kind, uint64_t key,
                    NSPoint point, float delta, NSString *text) {
    enqueueWithFlags(view, kind, key, point, delta, text, NSEvent.modifierFlags);
}

static uint64_t keyFor(NSEvent *event) {
    NSString *s = event.charactersIgnoringModifiers.uppercaseString;
    if (!s.length) return 0;
    unichar c = [s characterAtIndex:0];
    switch (c) {
        case NSDeleteCharacter: case NSBackspaceCharacter: return 8;
        case NSBackTabCharacter: case NSTabCharacter: return 9;
        case NSEnterCharacter: case NSCarriageReturnCharacter: return 13;
        case 27: return 27;
        case ' ': return 32;
        case NSPageUpFunctionKey: return 33;
        case NSPageDownFunctionKey: return 34;
        case NSEndFunctionKey: return 35;
        case NSHomeFunctionKey: return 36;
        case NSLeftArrowFunctionKey: return 37;
        case NSUpArrowFunctionKey: return 38;
        case NSRightArrowFunctionKey: return 39;
        case NSDownArrowFunctionKey: return 40;
        case NSDeleteFunctionKey: return 46;
        case NSMenuFunctionKey: return 93;
        // Raw ASCII punctuation overlaps the navigation and Delete key codes.
        // Printable text comes independently through insertText.
        case ';': case ':': return 186;
        case '=': case '+': return 187;
        case ',': case '<': return 188;
        case '-': case '_': return 189;
        case '.': case '>': return 190;
        case '/': case '?': return 191;
        case '`': case '~': return 192;
        case '[': case '{': return 219;
        case '\\': case '|': return 220;
        case ']': case '}': return 221;
        case '\'': case '"': return 222;
        default:
            if (c >= NSF1FunctionKey && c <= NSF24FunctionKey) return 112 + c - NSF1FunctionKey;
            if ((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')) return c;
            return 0;
    }
}

static NSString *plain(id value) {
    return [value isKindOfClass:NSAttributedString.class] ? [value string] : value;
}

// AppKit can deliver command characters through insertText. Rune accepts
// line breaks only within content and rejects other C0 and C1 controls.
static BOOL textInsertion(NSString *string) {
    BOOL lineBreak = NO;
    for (NSUInteger i = 0; i < string.length; ++i) {
        unichar c = [string characterAtIndex:i];
        if (c == '\n' || c == '\r') lineBreak = YES;
        else if (c < 32 || (c >= 127 && c <= 159)) return NO;
    }
    return string.length && (!lineBreak ||
        [string stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet].length);
}

@implementation SuiView
- (BOOL)isFlipped { return YES; }
- (BOOL)acceptsFirstResponder { return YES; }
- (void)dealloc {
    if (_drawing) CGContextRelease(_drawing);
}
- (BOOL)windowShouldClose:(NSWindow *)sender {
    enqueue(self, REQUEST_CLOSE, 0, NSZeroPoint, 0, nil);
    return NO;
}
- (void)windowDidResize:(NSNotification *)notification {
    enqueue(self, PAINT_FRAME, 0, NSZeroPoint, 0, nil);
}
- (void)windowDidChangeBackingProperties:(NSNotification *)notification {
    enqueue(self, PAINT_FRAME, 0, NSZeroPoint, 0, nil);
}
- (void)windowDidBecomeKey:(NSNotification *)notification {
    enqueue(self, FOCUS_IN, 0, NSZeroPoint, 0, nil);
}
- (void)windowDidResignKey:(NSNotification *)notification {
    self.controlClick = NO;
    [self clearMarkedText];
    [self.inputContext discardMarkedText];
    enqueue(self, CANCEL_POINTER, 0, NSZeroPoint, 0, nil);
    enqueue(self, FOCUS_OUT, 0, NSZeroPoint, 0, nil);
}
- (void)updateTrackingAreas {
    [super updateTrackingAreas];
    if (self.tracker) [self removeTrackingArea:self.tracker];
    self.tracker = [[NSTrackingArea alloc] initWithRect:NSZeroRect
        options:NSTrackingInVisibleRect | NSTrackingActiveInActiveApp |
                NSTrackingMouseMoved | NSTrackingMouseEnteredAndExited
        owner:self userInfo:nil];
    [self addTrackingArea:self.tracker];
}
- (void)pointer:(NSEvent *)event kind:(uint32_t)kind button:(uint64_t)key {
    NSPoint p = [self convertPoint:event.locationInWindow fromView:nil];
    CGFloat delta = kind == WHEEL ? event.scrollingDeltaY : 0;
    if (kind == WHEEL && event.hasPreciseScrollingDeltas) {
        key = 1;
        delta /= 40.0;
    }
    enqueueWithFlags(self, kind, key, p, delta, nil, event.modifierFlags);
}
- (void)mouseDown:(NSEvent *)e {
    self.controlClick = (e.modifierFlags & NSEventModifierFlagControl) != 0;
    [self pointer:e kind:POINTER_DOWN button:self.controlClick ? 2 : 1];
}
- (void)mouseUp:(NSEvent *)e {
    // Keep the original button if Control was released during the press.
    [self pointer:e kind:POINTER_UP button:self.controlClick ? 2 : 1];
    self.controlClick = NO;
}
- (void)rightMouseDown:(NSEvent *)e { [self pointer:e kind:POINTER_DOWN button:2]; }
- (void)rightMouseUp:(NSEvent *)e { [self pointer:e kind:POINTER_UP button:2]; }
- (void)otherMouse:(NSEvent *)e kind:(uint32_t)kind {
    // Match the desktop packet numbers for middle, back and forward.
    switch (e.buttonNumber) {
        case 2: [self pointer:e kind:kind button:3]; break;
        case 3: [self pointer:e kind:kind button:8]; break;
        case 4: [self pointer:e kind:kind button:9]; break;
    }
}
- (void)otherMouseDown:(NSEvent *)e { [self otherMouse:e kind:POINTER_DOWN]; }
- (void)otherMouseUp:(NSEvent *)e { [self otherMouse:e kind:POINTER_UP]; }
- (void)mouseMoved:(NSEvent *)e { [self pointer:e kind:POINTER_MOVE button:0]; }
- (void)mouseDragged:(NSEvent *)e { [self mouseMoved:e]; }
- (void)rightMouseDragged:(NSEvent *)e { [self mouseMoved:e]; }
- (void)otherMouseDragged:(NSEvent *)e { [self mouseMoved:e]; }
- (void)mouseExited:(NSEvent *)e { [self pointer:e kind:POINTER_LEAVE button:0]; }
- (void)scrollWheel:(NSEvent *)e { [self pointer:e kind:WHEEL button:0]; }
- (void)keyDown:(NSEvent *)event {
    // Candidate navigation belongs to the active input method.
    if (!self.hasMarkedText) {
        enqueueWithFlags(self, KEY_DOWN, keyFor(event), NSZeroPoint,
                         [event isARepeat] ? 1.0f : 0.0f, nil, event.modifierFlags);
    }
    if (!(event.modifierFlags & (NSEventModifierFlagCommand | NSEventModifierFlagControl))) {
        [self interpretKeyEvents:@[event]];
    }
}
- (void)keyUp:(NSEvent *)event {
    enqueueWithFlags(self, KEY_UP, keyFor(event), NSZeroPoint, 0, nil, event.modifierFlags);
}
- (void)doCommandBySelector:(SEL)selector {
    // Editing commands travel through KEY_DOWN. Prevent a duplicate insert or alert sound.
    if (selector == @selector(cancelOperation:)) [self clearMarkedText];
}
- (BOOL)hasMarkedText { return self.marked.length > 0; }
- (NSRange)markedRange {
    return self.hasMarkedText ? NSMakeRange(0, self.marked.length) : NSMakeRange(NSNotFound, 0);
}
- (NSRange)selectedRange { return self.markedSelection; }
- (void)setMarkedText:(id)text selectedRange:(NSRange)selection replacementRange:(NSRange)range {
    self.marked = plain(text);
    self.markedSelection = selection;
    // AppKit's selection is a UTF-16 range within the inserted string.
    uint64_t key = 0;
    NSUInteger n = self.marked.length;
    if (n && selection.location <= n && selection.length <= n - selection.location) {
        NSString *before = [self.marked substringToIndex:NSMaxRange(selection)];
        NSUInteger bytes = [before lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
        if (!before.length || bytes) key = (uint64_t)bytes + 1;
    }
    enqueue(self, COMPOSING, key, NSZeroPoint, 0, self.marked);
}
- (void)unmarkText {
    // AppKit confirms the current preedit when it unmarks without a replacement.
    NSString *confirmed = self.marked;
    [self clearMarkedText];
    if (textInsertion(confirmed)) enqueue(self, TEXT_INPUT, 0, NSZeroPoint, 0, confirmed);
}
- (void)clearMarkedText {
    if (self.hasMarkedText) enqueue(self, COMPOSING, 0, NSZeroPoint, 0, nil);
    self.marked = nil;
    self.markedSelection = NSMakeRange(0, 0);
}
- (NSArray<NSAttributedStringKey> *)validAttributesForMarkedText { return @[]; }
- (void)insertText:(id)text replacementRange:(NSRange)range {
    NSString *string = plain(text);
    if (!textInsertion(string)) return;
    [self clearMarkedText];
    enqueue(self, TEXT_INPUT, 0, NSZeroPoint, 0, string);
}
- (NSAttributedString *)attributedSubstringForProposedRange:(NSRange)range
                                               actualRange:(NSRangePointer)actual {
    if (!self.hasMarkedText || range.location >= self.marked.length) return nil;
    range.length = MIN(range.length, self.marked.length - range.location);
    if (actual) *actual = range;
    return [[NSAttributedString alloc] initWithString:[self.marked substringWithRange:range]];
}
- (NSUInteger)characterIndexForPoint:(NSPoint)point { return NSNotFound; }
- (NSRect)firstRectForCharacterRange:(NSRange)range actualRange:(NSRangePointer)actual {
    if (actual) *actual = NSMakeRange(range.location, 0);
    NSRect r = NSMakeRect(self.caret.x, self.caret.y, 1, 1);
    return [self.window convertRectToScreen:[self convertRect:r toView:nil]];
}
- (NSDragOperation)draggingEntered:(id<NSDraggingInfo>)sender {
    if (![sender.draggingPasteboard availableTypeFromArray:@[NSPasteboardTypeFileURL, NSPasteboardTypeString]])
        return NSDragOperationNone;
    return sender.draggingSourceOperationMask & NSDragOperationCopy;
}
- (BOOL)receiveDrop:(NSPasteboard *)board atPoint:(NSPoint)p {
    NSArray *urls = [board readObjectsForClasses:@[NSURL.class]
        options:@{NSPasteboardURLReadingFileURLsOnlyKey: @YES}];
    BOOL accepted = NO;
    for (NSURL *url in urls) {
        if (!url.isFileURL || !url.path.length ||
            (url.host.length && [url.host caseInsensitiveCompare:@"localhost"] != NSOrderedSame)) continue;
        enqueue(self, DROP_PATH, 0, p, 0, url.path);
        accepted = YES;
    }
    if (accepted) return YES;
    NSString *text = [board stringForType:NSPasteboardTypeString];
    if (!text.length) return NO;
    enqueue(self, DROP_TEXT, 0, p, 0, text);
    return YES;
}
- (BOOL)performDragOperation:(id<NSDraggingInfo>)sender {
    if (!(sender.draggingSourceOperationMask & NSDragOperationCopy)) return NO;
    NSPoint p = [self convertPoint:sender.draggingLocation fromView:nil];
    return [self receiveDrop:sender.draggingPasteboard atPoint:p];
}
- (void)chooseItem:(NSMenuItem *)item { self.selectedItem = item.tag; }
@end

@interface SuiDelegate : NSObject <NSApplicationDelegate>
@end
@implementation SuiDelegate
- (NSApplicationTerminateReply)applicationShouldTerminate:(NSApplication *)sender {
    for (NSWindow *window in windows.allValues) [window performClose:nil];
    return NSTerminateCancel;
}
@end
static SuiDelegate *delegate;

int32_t sui_start(void) {
    @autoreleasepool {
        if (![NSThread isMainThread] || windows) return 0;
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        delegate = [SuiDelegate new];
        NSApp.delegate = delegate;
        windows = [NSMutableDictionary dictionary];
        queue = [NSMutableArray array];
        NSMenu *bar = [NSMenu new];
        NSMenuItem *entry = [bar addItemWithTitle:@"" action:NULL keyEquivalent:@""];
        NSMenu *menu = [NSMenu new];
        [menu addItemWithTitle:@"Close Window" action:@selector(performClose:) keyEquivalent:@"w"];
        [menu addItemWithTitle:@"Quit" action:@selector(terminate:) keyEquivalent:@"q"];
        entry.submenu = menu;
        NSApp.mainMenu = bar;
        [NSApp finishLaunching];
        pendingLaunchActivation = YES;
        return 1;
    }
}

uint64_t sui_open(const char *title, size_t len, int32_t width, int32_t height) {
    @autoreleasepool {
        if (!windows || width <= 0 || height <= 0 || nextToken == UINT64_MAX) return 0;
        NSString *name = decode(title, len);
        if (!name) return 0;
        NSRect bounds = NSMakeRect(0, 0, width, height);
        NSWindow *window = [[NSWindow alloc] initWithContentRect:bounds
            styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable |
                      NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable
            backing:NSBackingStoreBuffered defer:NO];
        if (!window) return 0;
        window.releasedWhenClosed = NO;
        window.title = name;
        window.acceptsMouseMovedEvents = YES;
        SuiView *view = [[SuiView alloc] initWithFrame:bounds];
        view.token = ++nextToken;
        windows[@(view.token)] = window;
        window.contentView = view;
        window.delegate = view;
        view.wantsLayer = YES;
        view.surface = [CALayer layer];
        view.surface.frame = view.bounds;
        view.surface.autoresizingMask = kCALayerWidthSizable | kCALayerHeightSizable;
        [view.layer addSublayer:view.surface];
        [view registerForDraggedTypes:@[NSPasteboardTypeFileURL, NSPasteboardTypeString]];
        [window center];
        [window makeFirstResponder:view];
        [window makeKeyAndOrderFront:nil];
        if (pendingLaunchActivation && window.visible) activateForFocus();
        enqueue(view, PAINT_FRAME, 0, NSZeroPoint, 0, nil);
        return view.token;
    }
}

uint64_t sui_open_config(const char *title, size_t len, int32_t width, int32_t height, uint32_t flags) {
    return sui_open(title, len, width, height);
}
uint32_t sui_caption(uint64_t token, float height, float left, float right) { return 0; }
void sui_window_minimum(uint64_t token, int32_t width, int32_t height) {
    @autoreleasepool {
        NSWindow *window = windows[@(token)];
        NSSize size = window.contentMinSize;
        if (width > 0) size.width = width;
        if (height > 0) size.height = height;
        window.contentMinSize = size;
    }
}
uint32_t sui_reduced_motion(void) {
    @autoreleasepool { return NSWorkspace.sharedWorkspace.accessibilityDisplayShouldReduceMotion ? 1 : 0; }
}
uint32_t sui_refresh_hz(uint64_t token) {
    @autoreleasepool {
        if (@available(macOS 12.0, *)) return (uint32_t)windows[@(token)].screen.maximumFramesPerSecond;
        return 0;
    }
}
void sui_window_action(uint64_t token, uint32_t action) {
    @autoreleasepool {
        NSWindow *window = windows[@(token)];
        if (action == 3) [NSApp hide:nil];
        else if (action == 4) [NSApp unhide:nil];
        else if (action == 5) {
            if (!window || NSApp.hidden) return;
            if (window.miniaturized) [window deminiaturize:nil];
            if (!window.visible || window.miniaturized) return;
            activateForFocus();
            [window makeKeyAndOrderFront:nil];
        }
        else if (action == 1) [window miniaturize:nil];
        else [window zoom:nil];
    }
}
void sui_close(uint64_t token) {
    @autoreleasepool {
        NSWindow *window = windows[@(token)];
        SuiView *view = viewFor(token);
        view.token = 0;
        view.nodes = nil;
        [view setAccessibilityChildren:@[]];
        window.delegate = nil;
        [window close];
        [windows removeObjectForKey:@(token)];
        for (NSUInteger i = queue.count; i > 0; i--) {
            if (queue[i - 1].packet.window == token) [queue removeObjectAtIndex:i - 1];
        }
    }
}

void sui_stop(void) {
    @autoreleasepool {
        for (NSNumber *token in windows.allKeys) sui_close(token.unsignedLongLongValue);
        NSApp.delegate = nil;
        NSApp.mainMenu = nil;
        delegate = nil;
        pendingLaunchActivation = NO;
        windows = nil;
        queue = nil;
    }
}

void sui_redraw(uint64_t token) {
    @autoreleasepool { enqueue(viewFor(token), PAINT_FRAME, 0, NSZeroPoint, 0, nil); }
}

void sui_ime(uint64_t token, float x, float y) {
    @autoreleasepool {
        SuiView *view = viewFor(token);
        view.caret = NSMakePoint(x, y);
        [view.inputContext invalidateCharacterCoordinates];
    }
}

uint32_t sui_next(SuiEvent *out, uint32_t wait) {
    @autoreleasepool {
        if (!queue || !out) return 0;
        NSDate *deadline = wait == UINT32_MAX ? NSDate.distantFuture :
            [NSDate dateWithTimeIntervalSinceNow:wait / 1000.0];
        // At least one nonblocking poll per frame keeps animations from starving input.
        do {
            @autoreleasepool {
                waiting = !queue.count;
                NSEvent *event = [NSApp nextEventMatchingMask:NSEventMaskAny
                    untilDate:waiting ? deadline : NSDate.distantPast
                    inMode:NSDefaultRunLoopMode dequeue:YES];
                waiting = NO;
                if (event) [NSApp sendEvent:event];
                [NSApp updateWindows];
                if (!queue.count && (!event || deadline.timeIntervalSinceNow <= 0)) {
                    *out = (SuiEvent){.kind = IDLE};
                    return 1;
                }
            }
        } while (!queue.count);
        *out = queue.firstObject.packet;
        return 1 + (uint32_t)queue.firstObject.payload.length;
    }
}

uint32_t sui_next_ns(SuiEvent *packet, uint32_t ns) {
    return sui_next(packet, ns / 1000000 + (ns % 1000000 != 0));
}
void sui_take(char *out, size_t capacity) {
    @autoreleasepool {
        if (!queue.count) return;
        NSData *bytes = queue.firstObject.payload;
        if (out && bytes.length && bytes.length <= capacity) memcpy(out, bytes.bytes, bytes.length);
        [queue removeObjectAtIndex:0];
    }
}

static void ink(CGContextRef context, uint32_t rgba) {
    CGFloat r = (rgba >> 24) / 255.0;
    CGFloat g = ((rgba >> 16) & 255) / 255.0;
    CGFloat b = ((rgba >> 8) & 255) / 255.0;
    CGFloat a = (rgba & 255) / 255.0;
    CGContextSetRGBFillColor(context, r, g, b, a);
    CGContextSetRGBStrokeColor(context, r, g, b, a);
}

static void drawTracked(uint64_t token, float x, float y, float w, float h, const char *bytes,
                        size_t count, float size, uint32_t color, uint32_t weight, float spacing);
#include "premium_mac.inc"

uint32_t sui_render_backdrop(uint64_t token, uint32_t save) {
    (void)token; (void)save;
    return 0;
}

uint32_t sui_render_begin(uint64_t token, uint32_t background) {
    @autoreleasepool {
        SuiView *view = viewFor(token);
        if (!view || view.drawing) return 0;
        CGFloat scale = view.window.backingScaleFactor;
        NSSize size = view.bounds.size;
        CGFloat width = ceil(size.width * scale), height = ceil(size.height * scale);
        if (!(width > 0 && height > 0 && width * height <= 134217728)) return 0;
        CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
        if (!space) return 0;
        CGContextRef context = CGBitmapContextCreate(NULL, width, height, 8, 0, space,
            kCGImageAlphaPremultipliedFirst | kCGBitmapByteOrder32Little);
        CGColorSpaceRelease(space);
        if (!context) return 0;
        view.drawing = context;
        view.clipDepth = 0;
        CGContextTranslateCTM(context, 0, height);
        CGContextScaleCTM(context, scale, -scale);
        ink(context, background);
        CGContextFillRect(context, view.bounds);
        return 1;
    }
}

uint32_t sui_render_end(uint64_t token) {
    @autoreleasepool {
        SuiView *view = viewFor(token);
        if (!view.drawing) return 0;
        CGImageRef frame = view.clipDepth ? NULL : CGBitmapContextCreateImage(view.drawing);
        CGContextRelease(view.drawing);
        view.drawing = NULL;
        if (!frame) return 0;
        [CATransaction begin];
        [CATransaction setDisableActions:YES];
        view.surface.frame = view.bounds;
        view.surface.contentsScale = view.window.backingScaleFactor;
        view.surface.contents = (__bridge id)frame;
        [CATransaction commit];
        CGImageRelease(frame);
        [CATransaction flush];
        return 1;
    }
}

void sui_render_box(uint64_t token, float x, float y, float w, float h,
                    uint32_t color, float radius, float stroke) {
    @autoreleasepool {
        CGContextRef context = viewFor(token).drawing;
        if (!context || w <= 0 || h <= 0) return;
        CGRect rect = CGRectMake(x, y, w, h);
        ink(context, color);
        if (radius > 0) {
            CGPathRef path = CGPathCreateWithRoundedRect(rect, radius, radius, NULL);
            if (!path) return;
            CGContextAddPath(context, path);
            CGPathRelease(path);
        } else {
            CGContextAddRect(context, rect);
        }
        if (stroke > 0) {
            CGContextSetLineWidth(context, stroke);
            CGContextStrokePath(context);
        } else {
            CGContextFillPath(context);
        }
    }
}

void sui_render_line(uint64_t token, float x, float y, float x2, float y2,
                     uint32_t color, float stroke) {
    @autoreleasepool {
        CGContextRef context = viewFor(token).drawing;
        if (!context) return;
        ink(context, color);
        CGContextSetLineWidth(context, stroke);
        CGContextMoveToPoint(context, x, y);
        CGContextAddLineToPoint(context, x2, y2);
        CGContextStrokePath(context);
    }
}

void sui_render_clip(uint64_t token, float x, float y, float w, float h) {
    @autoreleasepool {
        SuiView *view = viewFor(token);
        if (!view.drawing) return;
        CGContextSaveGState(view.drawing);
        CGContextClipToRect(view.drawing, CGRectMake(x, y, MAX(w, 0), MAX(h, 0)));
        view.clipDepth++;
    }
}

void sui_render_unclip(uint64_t token) {
    @autoreleasepool {
        SuiView *view = viewFor(token);
        if (!view.drawing || !view.clipDepth) return;
        CGContextRestoreGState(view.drawing);
        view.clipDepth--;
    }
}

typedef struct SuiMetrics {
    float width, height, baseline;
} SuiMetrics;

static NSFontWeight fontWeight(uint32_t weight) {
    if (weight >= 900) return NSFontWeightBlack;
    if (weight >= 800) return NSFontWeightHeavy;
    if (weight >= 700) return NSFontWeightBold;
    if (weight >= 600) return NSFontWeightSemibold;
    if (weight >= 500) return NSFontWeightMedium;
    if (weight >= 400) return NSFontWeightRegular;
    if (weight >= 300) return NSFontWeightLight;
    if (weight >= 200) return NSFontWeightThin;
    return NSFontWeightUltraLight;
}

static CTLineRef spacedLine(NSString *text, float size, uint32_t weight, SuiMetrics *metrics, NSNumber *spacing) {
    if (!text || !(size > 0) || !isfinite(size)) return NULL;
    uint32_t family = weight & 0xfffff000u;
    NSFont *font = nil;
    if (family == 0x53551000u || family == 0x53552000u) {
        weight &= 0xfffu;
        if (family == 0x53551000u) {
            font = [NSFont fontWithName:(weight >= 600 ? @"Georgia-Bold" : @"Georgia") size:size];
        } else {
            font = [NSFont monospacedSystemFontOfSize:size weight:fontWeight(weight)];
        }
    }
    if (!font) font = [NSFont systemFontOfSize:size weight:fontWeight(weight)];
    NSMutableDictionary *attributes = [@{
        NSFontAttributeName: font, (__bridge NSString *)kCTForegroundColorFromContextAttributeName: @YES
    } mutableCopy];
    if (spacing) attributes[NSKernAttributeName] = spacing;
    NSAttributedString *attributed = [[NSAttributedString alloc] initWithString:text attributes:attributes];
    CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)attributed);
    if (line && metrics) {
        CGFloat ascent, descent, leading;
        metrics->width = CTLineGetTypographicBounds(line, &ascent, &descent, &leading);
        metrics->baseline = MAX(ascent, font.ascender);
        metrics->height = metrics->baseline + MAX(descent, -font.descender) + MAX(leading, 0);
    }
    return line;
}

static CTLineRef createLine(NSString *text, float size, uint32_t weight, SuiMetrics *metrics) {
    return spacedLine(text,size,weight,metrics,nil);
}

uint32_t sui_render_install_font(const char *path, size_t n, float tracking, float at, float em) {
    (void)path; (void)n; (void)tracking; (void)at; (void)em;
    return 0;
}

uint32_t sui_render_tracked_metrics(const char *bytes, size_t count, float size, uint32_t weight,
                                    float tracking, SuiMetrics *out) {
    @autoreleasepool {
        if (!out || !isfinite(tracking)) return 0;
        CTLineRef line = spacedLine(decode(bytes, count), size, weight, out, tracking != 0 ? @(tracking) : nil);
        if (!line) return 0;
        CFRelease(line);
        return 1;
    }
}

uint32_t sui_render_metrics(const char *bytes, size_t count, float size, uint32_t weight, SuiMetrics *out) {
    return sui_render_tracked_metrics(bytes,count,size,weight,0,out);
}

// Core Text positions trailing RTL spaces at negative x. The scene's
// physical left origin includes them, just like its measured line width.
static CGFloat lineInset(CTLineRef line) {
    CFRange range = CTLineGetStringRange(line);
    if (!range.length || !CTLineGetTrailingWhitespaceWidth(line)) return 0;
    CGFloat end = CTLineGetOffsetForStringIndex(line,range.location + range.length,NULL);
    return end < 0 ? -end : 0;
}

// At a direction change both logical edges can have the same pair of
// offsets. Choose the primary edge of the enclosing run. At line end
// the last embedded run has no following glyph, so use its far edge.
static CGFloat primaryOffset(CTLineRef line, CFIndex at) {
    CGFloat other;
    CGFloat x = CTLineGetOffsetForStringIndex(line,at,&other);
    if (x == other) return x;
    CFRange text = CTLineGetStringRange(line);
    BOOL end = at == text.location + text.length;
    CFArrayRef runs = CTLineGetGlyphRuns(line);
    for (CFIndex i = 0; i < CFArrayGetCount(runs); ++i) {
        CTRunRef run = CFArrayGetValueAtIndex(runs,i);
        CFRange r = CTRunGetStringRange(run);
        if ((end ? r.location + r.length : r.location) != at) continue;
        BOOL rtl = (CTRunGetStatus(run) & kCTRunStatusRightToLeft) != 0;
        return rtl == end ? MAX(x,other) : MIN(x,other);
    }
    return x;
}

uint64_t sui_render_hit(const char *bytes, size_t count, float size, uint32_t weight, float x) {
    @autoreleasepool {
        NSString *text = decode(bytes, count);
        CTLineRef line = createLine(text, size, weight, NULL);
        if (!line) return UINT64_MAX;
        CGFloat local = x - lineInset(line);
        CFIndex index = CTLineGetStringIndexForPosition(line, CGPointMake(local, 0));
        if (index > 0 && index < (CFIndex)text.length) {
            NSRange cluster = [text rangeOfComposedCharacterSequenceAtIndex:index];
            if (index != (CFIndex)cluster.location) {
                CGFloat a = primaryOffset(line,cluster.location);
                CGFloat b = primaryOffset(line,NSMaxRange(cluster));
                index = fabs(local - a) < fabs(local - b) ? cluster.location : NSMaxRange(cluster);
            }
        }
        CFRelease(line);
        if (index == kCFNotFound) return count ? UINT64_MAX : 0;
        if (index < 0 || (NSUInteger)index > text.length) return UINT64_MAX;
        return [[text substringToIndex:index] lengthOfBytesUsingEncoding:NSUTF8StringEncoding];
    }
}

uint32_t sui_render_caret(float w, float h, const char *bytes, size_t count, uint64_t byte,
                          float size, uint32_t weight, SuiCaret *out) {
    @autoreleasepool {
        if (!out || (!bytes && count) || !(w > 0) || !(h > 0) || byte > count) return 0;
        NSString *before = decode(bytes, byte);
        if (!before) return 0;
        SuiMetrics metrics;
        CTLineRef line = createLine(decode(bytes, count), size, weight, &metrics);
        if (!line) return 0;
        out->x = count ? lineInset(line) + primaryOffset(line,before.length) : 0;
        out->y = (h - metrics.height) * 0.5f;
        out->height = metrics.height;
        CFRelease(line);
        return 1;
    }
}

void sui_render_label(uint64_t token, float x, float y, float w, float h,
                      const char *bytes, size_t count, float size, uint32_t color, uint32_t weight) {
    drawTracked(token,x,y,w,h,bytes,count,size,color,weight,NAN);
}

static void drawTracked(uint64_t token, float x, float y, float w, float h, const char *bytes,
                        size_t count, float size, uint32_t color, uint32_t weight, float spacing) {
    @autoreleasepool {
        CGContextRef context = viewFor(token).drawing;
        if (!context) return;
        SuiMetrics metrics;
        CTLineRef line = spacedLine(decode(bytes,count),size,weight,&metrics,isfinite(spacing) ? @(spacing) : nil);
        if (!line) return;
        CGContextSaveGState(context);
        CGContextClipToRect(context, CGRectMake(x, y, w, h));
        CGContextTranslateCTM(context, x + lineInset(line), y + (h - metrics.height) * 0.5 + metrics.baseline);
        CGContextScaleCTM(context, 1, -1);
        CGContextSetTextMatrix(context, CGAffineTransformIdentity);
        CGContextSetTextPosition(context, 0, 0);
        ink(context, color);
        CTLineDraw(line, context);
        CGContextRestoreGState(context);
        CFRelease(line);
    }
}

uint32_t sui_render_cursor_stops(const char *s, size_t n, float size, uint32_t weight,
        const uint64_t *offsets, size_t count, float *positions, size_t capacity) {
    @autoreleasepool {
        if (!sui_cursor_request(s,n,size,offsets,count,positions,capacity)) return 0;
        NSString *text = decode(s,n);
        CTLineRef line = createLine(text,size,weight,NULL);
        if (!line) return 0;
        CGFloat inset = lineInset(line);
        uint32_t at = 0;
        for (size_t i = 0; i < count; ++i) {
            if (i) at += sui_utf16_units(s,offsets[i-1],offsets[i]);
            if (at > text.length) { CFRelease(line); return 0; }
            positions[i] = n ? inset + primaryOffset(line,at) : 0;
        }
        CFRelease(line);
        return 1;
    }
}

void sui_render_mark(uint64_t token, float x, float y, float w, float h,
                     const char *bytes, size_t count, uint64_t first, uint64_t last,
                     float size, uint32_t color, uint32_t weight) {
    @autoreleasepool {
        CGContextRef context = viewFor(token).drawing;
        if (!context || first > last || last > count) return;
        NSString *before = decode(bytes, first), *through = decode(bytes, last);
        if (!before || !through) return;
        SuiMetrics metrics;
        CTLineRef line = createLine(decode(bytes, count), size, weight, &metrics);
        if (!line) return;
        CGFloat inset = lineInset(line);
        CGFloat a = inset + primaryOffset(line,before.length);
        CGFloat b = first == last ? a : inset + primaryOffset(line,through.length);
        CGFloat top = y + (h - metrics.height) * 0.5;
        CGContextSaveGState(context);
        CGContextClipToRect(context, CGRectMake(x, y, w, h));
        ink(context, color);
        CGContextFillRect(context, CGRectMake(x + MIN(a, b), top,
                                              first == last ? 1 : fabs(b - a), metrics.height));
        CGContextRestoreGState(context);
        CFRelease(line);
    }
}

uint64_t sui_clipboard_read(uint64_t token, char *out, size_t cap) {
    @autoreleasepool {
        if (!viewFor(token)) return 0;
        return copyText([NSPasteboard.generalPasteboard stringForType:NSPasteboardTypeString], out, cap);
    }
}

uint32_t sui_clipboard_write(uint64_t token, const char *bytes, size_t len) {
    @autoreleasepool {
        NSString *text = decode(bytes, len);
        if (!viewFor(token) || !text) return 0;
        NSPasteboard *pasteboard = NSPasteboard.generalPasteboard;
        [pasteboard clearContents];
        return [pasteboard setString:text forType:NSPasteboardTypeString];
    }
}

uint64_t sui_file_dialog(uint64_t token, uint32_t save, char *out, size_t cap) {
    @autoreleasepool {
        if (!viewFor(token)) return 0;
        [windows[@(token)] makeKeyAndOrderFront:nil];
        NSSavePanel *panel = save ? NSSavePanel.savePanel : NSOpenPanel.openPanel;
        if ([panel runModal] != NSModalResponseOK) return 0;
        return copyText(panel.URL.path, out, cap);
    }
}

static NSString *takeString(const char *bytes, size_t len, size_t *offset) {
    if (*offset >= len) return nil;
    const char *begin = bytes + *offset;
    const char *end = memchr(begin, 0, len - *offset);
    if (!end) return nil;
    *offset += (size_t)(end - begin) + 1;
    return decode(begin, (size_t)(end - begin));
}

uint32_t sui_context_menu(uint64_t token, const char *bytes, size_t len) {
    @autoreleasepool {
        SuiView *view = viewFor(token);
        if (!view || !bytes || !len) return 0;
        NSMenu *menu = [NSMenu new];
        size_t offset = 0;
        while (offset < len) {
            NSString *label = takeString(bytes, len, &offset);
            if (!label) return 0;
            if (!label.length) {
                [menu addItem:NSMenuItem.separatorItem];
                continue;
            }
            NSMenuItem *item = [menu addItemWithTitle:label action:@selector(chooseItem:) keyEquivalent:@""];
            item.target = view;
            item.tag = menu.numberOfItems;
        }
        view.selectedItem = 0;
        [menu popUpMenuPositioningItem:nil atLocation:NSEvent.mouseLocation inView:nil];
        return (uint32_t)view.selectedItem;
    }
}

_Static_assert(sizeof(SemanticEntry) == 32, "SemanticEntry ABI");

@interface SuiNode : NSAccessibilityElement
@property(nonatomic, weak) SuiView *owner;
@property(nonatomic) uint64_t identity;
@property(nonatomic) uint32_t wireRole;
@property(nonatomic) BOOL actionable;
@end

@implementation SuiNode
- (BOOL)accessibilityPerformPress {
    SuiView *view = self.owner;
    if (!view.token || view.nodes[@(self.identity)] != self || !self.actionable) return NO;
    enqueue(view, ACTIVATE, self.identity, NSZeroPoint, 0, nil);
    return YES;
}
@end

static NSAccessibilityRole roleFor(const SemanticEntry *entry) {
    switch (entry->role) {
        case SUI_BUTTON: return NSAccessibilityButtonRole;
        case SUI_COLUMN_HEADER: return entry->state & 256 ? NSAccessibilityColumnRole : NSAccessibilityButtonRole;
        case SUI_TEXT: case SUI_STATUS: case SUI_ALERT: return NSAccessibilityStaticTextRole;
        case SUI_EDITOR: return entry->state & 128 ? NSAccessibilityTextAreaRole : NSAccessibilityTextFieldRole;
        case SUI_CHECKBOX: case SUI_SWITCH: return NSAccessibilityCheckBoxRole;
        case SUI_LIST: case SUI_DESCRIPTION_LIST: return NSAccessibilityListRole;
        case SUI_TERM: case SUI_DEFINITION: return NSAccessibilityStaticTextRole;
        case SUI_LIST_ITEM: case SUI_TABLE_ROW: case SUI_TREE_ITEM: return NSAccessibilityRowRole;
        case SUI_TABLE: case SUI_GRID: return NSAccessibilityTableRole;
        case SUI_TREE: return NSAccessibilityOutlineRole;
        case SUI_GRID_CELL: case SUI_TABLE_CELL: return NSAccessibilityCellRole;
        case SUI_SPIN_BUTTON: return NSAccessibilityIncrementorRole;
        case SUI_LINK: return NSAccessibilityLinkRole;
        case SUI_SLIDER: return NSAccessibilitySliderRole;
        case SUI_PROGRESS_BAR: return NSAccessibilityProgressIndicatorRole;
        case SUI_WINDOW: case SUI_DIALOG: case SUI_ALERT_DIALOG: return NSAccessibilityWindowRole;
        case SUI_RADIO_GROUP: return NSAccessibilityRadioGroupRole;
        case SUI_RADIO: case SUI_TAB: return NSAccessibilityRadioButtonRole;
        case SUI_TAB_LIST: return NSAccessibilityTabGroupRole;
        case SUI_MENU: return NSAccessibilityMenuRole;
        case SUI_MENU_ITEM: case SUI_CHECK_MENU_ITEM: case SUI_RADIO_MENU_ITEM: return NSAccessibilityMenuItemRole;
        case SUI_COMBOBOX: return NSAccessibilityComboBoxRole;
        case SUI_MENU_BAR: return NSAccessibilityMenuBarRole;
        case SUI_TOOLBAR: return NSAccessibilityToolbarRole;
        default: return NSAccessibilityGroupRole;
    }
}

uint32_t sui_accessibility_publish(uint64_t token, const SemanticEntry *entries,
                                   size_t count, const char *bytes, size_t len) {
    @autoreleasepool {
        SuiView *view = viewFor(token);
        if (!view || count > len / 2 || (count && (!bytes || !entries))) return 0;
        size_t pos = 0;
        NSMutableArray<NSString *> *strings = [NSMutableArray arrayWithCapacity:count * 2];
        for (size_t i = 0; i < count * 2; ++i) {
            if ((i & 1) && !sui_valid_value(&entries[i / 2],pos < len && bytes[pos])) return 0;
            NSString *string = takeString(bytes, len, &pos);
            if (!string) return 0;
            [strings addObject:string];
        }
        if (pos != len) return 0;
        NSMutableArray *children = [NSMutableArray arrayWithCapacity:count];
        NSMutableDictionary *nodes = [NSMutableDictionary dictionaryWithCapacity:count];
        uint64_t focused = 0;
        for (size_t i = 0; i < count; ++i) {
            const SemanticEntry *entry = &entries[i];
            NSNumber *key = @(entry->key);
            SuiNode *node = (SuiNode *)view.nodes[key] ?: [SuiNode new];
            if (sui_live(entry) && (node.wireRole != entry->role || ![node.accessibilityLabel isEqual:strings[i * 2]] ||
                ![node.accessibilityValue isEqual:strings[i * 2 + 1]])) {
                NSString *title = strings[i * 2], *detail = strings[i * 2 + 1];
                NSString *message = detail.length ? [NSString stringWithFormat:@"%@. %@", title, detail] : title;
                NSAccessibilityPostNotificationWithUserInfo(view, NSAccessibilityAnnouncementRequestedNotification,
                    @{ NSAccessibilityAnnouncementKey: message, NSAccessibilityPriorityKey:
                        @(entry->role == SUI_ALERT ? NSAccessibilityPriorityHigh : NSAccessibilityPriorityMedium) });
            }
            node.owner = view;
            node.identity = entry->key;
            node.wireRole = entry->role;
            node.actionable = sui_actionable(entry);
            [node setAccessibilityParent:view];
            [node setAccessibilityRole:roleFor(entry)];
            BOOL dialog = entry->role == SUI_DIALOG || entry->role == SUI_ALERT_DIALOG;
            [node setAccessibilitySubrole:dialog ? NSAccessibilityDialogSubrole :
                entry->state & SUI_MASKED ? NSAccessibilitySecureTextFieldSubrole :
                entry->role == SUI_SWITCH ? NSAccessibilitySwitchSubrole : nil];
            [node setAccessibilityLabel:strings[i * 2]];
            if (entry->role == SUI_CHECKBOX || entry->role == SUI_SWITCH || entry->role == SUI_RADIO ||
                entry->role == SUI_CHECK_MENU_ITEM || entry->role == SUI_RADIO_MENU_ITEM || entry->role == SUI_TAB) {
                unsigned flag = entry->role == SUI_TAB ? 8 : 4;
                NSNumber *value = (entry->state & 64) ? @2 : @((entry->state & flag) != 0);
                id previous = node.accessibilityValue;
                [node setAccessibilityValue:value];
                if (previous && ![previous isEqual:value])
                    NSAccessibilityPostNotification(node, NSAccessibilityValueChangedNotification);
            }
            else [node setAccessibilityValue:strings[i * 2 + 1]];
            [node setAccessibilityEnabled:!(entry->state & 2)];
            [node setAccessibilitySelected:(entry->state & 8) != 0];
            if ((entry->state & 48) || node.isAccessibilityExpanded)
                [node setAccessibilityExpanded:(entry->state & 16) != 0];
            [node setAccessibilityFocused:(entry->state & 1) != 0];
            [node setAccessibilityFrameInParentSpace:NSMakeRect(entry->x, entry->y, entry->width, entry->height)];
            if (entry->state & 1) focused = entry->key;
            nodes[key] = node;
            [children addObject:node];
        }
        BOOL changed = ![view.nodes isEqualToDictionary:nodes];
        view.nodes = nodes;
        [view setAccessibilityChildren:children];
        if (changed) NSAccessibilityPostNotification(view, NSAccessibilityLayoutChangedNotification);
        if (focused && focused != view.focusKey) {
            NSAccessibilityPostNotification(nodes[@(focused)], NSAccessibilityFocusedUIElementChangedNotification);
        }
        view.focusKey = focused;
        return 1;
    }
}
