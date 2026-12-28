#import <UIKit/UIKit.h>
#include "commands.h"

static UIColor *ink(uint32_t color) {
    return [UIColor colorWithRed:(color >> 24) / 255.0 green:((color >> 16) & 255) / 255.0
                           blue:((color >> 8) & 255) / 255.0 alpha:(color & 255) / 255.0];
}

@interface LightsView : UIView {
    uint32_t state;
    SuiMobileFrame frameData;
#if TARGET_OS_SIMULATOR
    BOOL probeStarted;
#endif
}
@end

@implementation LightsView
- (void)step:(uint32_t)kind key:(uint32_t)key at:(CGPoint)point {
    CGSize size = self.bounds.size;
    if (size.width <= 0 || size.height <= 0) return;
    uint32_t next = sui_mobile_frame(&frameData, state, kind, key, point.x, point.y,
                                     size.width, size.height, self.contentScaleFactor);
    if (next == UINT32_MAX) {
        [NSException raise:NSInternalInconsistencyException format:@"BLOOD rejected frame"];
    }
    state = next;
    self.isAccessibilityElement = YES;
    self.accessibilityLabel = [NSString stringWithUTF8String:frameData.label];
    self.accessibilityValue = [NSString stringWithUTF8String:frameData.value];
    self.accessibilityTraits = UIAccessibilityTraitButton |
        ((frameData.flags & 4) ? UIAccessibilityTraitSelected : 0);
    self.accessibilityFrame = UIAccessibilityConvertFrameToScreenCoordinates(
        CGRectMake(frameData.x, frameData.y, frameData.width, frameData.height), self);
    [self setNeedsDisplay];
}
- (void)layoutSubviews {
    [super layoutSubviews];
    [self step:1 key:0 at:CGPointZero];
}
- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self step:3 key:1 at:[touches.anyObject locationInView:self]];
}
- (void)touchesMoved:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self step:5 key:1 at:[touches.anyObject locationInView:self]];
}
- (void)touchesEnded:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self step:4 key:1 at:[touches.anyObject locationInView:self]];
}
- (void)touchesCancelled:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    [self step:16 key:0 at:CGPointZero];
}
- (BOOL)accessibilityActivate {
    [self step:14 key:(uint32_t)frameData.key at:CGPointZero];
    return YES;
}
#if TARGET_OS_SIMULATOR
- (void)probe {
    BOOL valid = self.window != nil && frameData.key == 1 && frameData.role == 4 &&
                 frameData.count == 3 && !(frameData.flags & 4);
    CGPoint center = CGPointMake(frameData.x + frameData.width / 2, frameData.y + frameData.height / 2);
    [self step:3 key:1 at:center];
    [self step:16 key:0 at:CGPointZero];
    [self step:4 key:1 at:center];
    valid = valid && !(frameData.flags & 4);
    [self step:3 key:1 at:center];
    [self step:4 key:1 at:center];
    valid = valid && (frameData.flags & 4) && [self.accessibilityValue isEqualToString:@"Lights on"];
    valid = valid && [self accessibilityActivate] && !(frameData.flags & 4);
    NSString *path = [NSHomeDirectory() stringByAppendingPathComponent:@"Documents/lights-check.txt"];
    NSString *result = valid ? @"passed" : @"failed";
    NSError *error = nil;
    if (![result writeToFile:path atomically:YES encoding:NSUTF8StringEncoding error:&error]) {
        NSLog(@"Failed to record test result: %@", error);
    }
}
#endif
- (void)drawRect:(CGRect)rect {
    CGContextRef context = UIGraphicsGetCurrentContext();
    [ink(frameData.background) setFill];
    UIRectFill(self.bounds);
    for (uint32_t i = 0; i < frameData.count; ++i) {
        SuiOp *op = &frameData.ops[i];
        CGRect box = CGRectMake(op->x, op->y, op->width, op->height);
        switch (op->kind) {
            case 1: {
                UIBezierPath *path = [UIBezierPath bezierPathWithRoundedRect:box cornerRadius:op->size];
                [ink(op->rgba) set];
                if (op->stroke > 0) { path.lineWidth = op->stroke; [path stroke]; }
                else [path fill];
                break;
            }
            case 2: {
                UIFontWeight weight = op->weight >= 600 ? UIFontWeightSemibold : UIFontWeightRegular;
                UIFont *font = [UIFont systemFontOfSize:op->size weight:weight];
                NSString *text = [NSString stringWithUTF8String:op->text];
                CGContextSaveGState(context);
                CGContextClipToRect(context, box);
                [text drawAtPoint:CGPointMake(box.origin.x, CGRectGetMidY(box) - font.lineHeight / 2)
                    withAttributes:@{NSFontAttributeName:font, NSForegroundColorAttributeName:ink(op->rgba)}];
                CGContextRestoreGState(context);
                break;
            }
            case 3:
                [ink(op->rgba) setStroke];
                CGContextSetLineWidth(context, op->stroke);
                CGContextMoveToPoint(context, op->x, op->y);
                CGContextAddLineToPoint(context, op->width, op->height);
                CGContextStrokePath(context);
                break;
            case 4:
                CGContextSaveGState(context);
                CGContextClipToRect(context, box);
                break;
            case 5: CGContextRestoreGState(context); break;
        }
    }
#if TARGET_OS_SIMULATOR
    if (!probeStarted && [NSProcessInfo.processInfo.arguments containsObject:@"--salty-smoke"]) {
        probeStarted = YES;
        dispatch_async(dispatch_get_main_queue(), ^{ [self probe]; });
    }
#endif
}
@end

@interface LightsController : UIViewController
@end
@implementation LightsController
- (void)loadView { self.view = [LightsView new]; }
@end

@interface LightsScene : UIResponder <UIWindowSceneDelegate>
@property(nonatomic, strong) UIWindow *window;
@end
@implementation LightsScene
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session
      options:(UISceneConnectionOptions *)options {
    self.window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    self.window.rootViewController = [LightsController new];
    [self.window makeKeyAndVisible];
}
@end

@interface LightsApp : UIResponder <UIApplicationDelegate>
@end
@implementation LightsApp
- (UISceneConfiguration *)application:(UIApplication *)app
    configurationForConnectingSceneSession:(UISceneSession *)session
    options:(UISceneConnectionOptions *)options {
    UISceneConfiguration *config = [[UISceneConfiguration alloc] initWithName:@"Lights" sessionRole:session.role];
    config.delegateClass = LightsScene.class;
    return config;
}
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(LightsApp.class));
    }
}
