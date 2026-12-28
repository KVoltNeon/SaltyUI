#include "path_stream.h"

void sui_render_premium(uint64_t id_, uint32_t kind, float x, float y, float w, float h,
                        const char *s, size_t n, uint32_t a, uint32_t b, float radius, float width) {
    @autoreleasepool {
        SuiView *view = viewFor(id_);
        CGContextRef ctx = view.drawing;
        if (!ctx || w <= 0 || h <= 0) return;
        CGContextSaveGState(ctx);
        if (kind == 4) {
            CGContextBeginPath(ctx);
            float p[6];
            size_t i = 0;
            while (i < n) {
                switch (next_segment(s, n, &i, p)) {
                    case 'M': CGContextMoveToPoint(ctx, p[0], p[1]); break;
                    case 'L': CGContextAddLineToPoint(ctx, p[0], p[1]); break;
                    case 'C': CGContextAddCurveToPoint(ctx, p[0], p[1], p[2], p[3], p[4], p[5]); break;
                    case 'Z': CGContextClosePath(ctx); break;
                    default: CGContextBeginPath(ctx); CGContextRestoreGState(ctx); return;
                }
            }
            ink(ctx, a);
            CGContextSetRGBStrokeColor(ctx, (b>>24)/255., ((b>>16)&255)/255., ((b>>8)&255)/255., (b&255)/255.);
            CGContextSetLineWidth(ctx, width);
            CGContextSetLineJoin(ctx, kCGLineJoinRound);
            CGContextSetLineCap(ctx, kCGLineCapRound);
            CGContextDrawPath(ctx, (b&255) && width > 0 ? kCGPathEOFillStroke : kCGPathEOFill);
        } else {
            CGRect rect = CGRectMake(x, y, w, h);
            CGPathRef mask = CGPathCreateWithRoundedRect(rect, radius, radius, NULL);
            if (!mask) { CGContextRestoreGState(ctx); return; }
            CGContextAddPath(ctx, mask);
            CGPathRelease(mask);
            CGContextClip(ctx);
            if (kind == 1 && n && n < 32768 && !memchr(s, 0, n)) {
                NSString *path = decode(s, n);
                if (!view.pictures) {
                    view.pictures = [NSCache new];
                    view.pictures.countLimit = 32;
                    view.pictures.totalCostLimit = 96*1024*1024;
                }
                NSImage *image = path ? [view.pictures objectForKey:path] : nil;
                if (path && !image) {
                    image = [[NSImage alloc] initWithContentsOfFile:path];
                    if (image && image.size.width * image.size.height <= 16777216)
                        [view.pictures setObject:image forKey:path cost:4*image.size.width*image.size.height];
                    else image = nil;
                }
                CGImageRef frame = [image CGImageForProposedRect:NULL context:nil hints:nil];
                if (frame) {
                    CGFloat iw = CGImageGetWidth(frame), ih = CGImageGetHeight(frame);
                    CGFloat k = MAX(w / iw, h / ih);
                    CGContextTranslateCTM(ctx, x + (w-iw*k)*.5, y + (h+ih*k)*.5);
                    CGContextScaleCTM(ctx, k, -k);
                    CGContextDrawImage(ctx, CGRectMake(0, 0, iw, ih), frame);
                }
            } else if (kind == 2 || kind == 3) {
                CGFloat colors[] = {(a>>24)/255., ((a>>16)&255)/255., ((a>>8)&255)/255., (a&255)/255.,
                                    (b>>24)/255., ((b>>16)&255)/255., ((b>>8)&255)/255., (b&255)/255.};
                CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
                CGGradientRef gradient = CGGradientCreateWithColorComponents(space, colors, NULL, 2);
                CGColorSpaceRelease(space);
                if (gradient) {
                    CGContextDrawLinearGradient(ctx, gradient, CGPointMake(x,y),
                        CGPointMake(kind == 2 ? x+w : x, kind == 3 ? y+h : y), 0);
                    CGGradientRelease(gradient);
                }
            }
        }
        CGContextRestoreGState(ctx);
    }
}
