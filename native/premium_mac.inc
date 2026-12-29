#include "path_stream.h"

void sui_render_premium(uint64_t id_, uint32_t kind, float x, float y, float w, float h,
                        const char *s, size_t n, uint32_t a, uint32_t b, float radius, float width) {
    @autoreleasepool {
        SuiView *view = viewFor(id_);
        CGContextRef ctx = view.drawing;
        if (!ctx || w <= 0 || h <= 0) return;
        if (kind == 11) {
            drawTracked(id_,x,y,w,h,s,n,radius,a,b,width);
            return;
        }
        if (kind == 12) {
            CGContextSaveGState(ctx);
            CGPathRef mask = CGPathCreateWithRoundedRect(CGRectMake(x,y,w,h),radius,radius,NULL);
            CGContextAddPath(ctx,mask);
            CGPathRelease(mask);
            CGContextClip(ctx);
            CGContextBeginTransparencyLayer(ctx,NULL);
            return;
        }
        if (kind == 13) {
            CGContextEndTransparencyLayer(ctx);
            CGContextRestoreGState(ctx);
            return;
        }
        if (kind == 9) {
            CGContextSaveGState(ctx);
            CGContextSetAlpha(ctx, width);
            CGContextBeginTransparencyLayer(ctx, NULL);
            CGContextTranslateCTM(ctx, x, y);
            CGContextScaleCTM(ctx, w, w);
            CGContextTranslateCTM(ctx, -x, -y);
            return;
        }
        if (kind == 10) {
            CGContextEndTransparencyLayer(ctx);
            CGContextRestoreGState(ctx);
            return;
        }
        CGContextSaveGState(ctx);
        BOOL vector = kind == 7 || kind == 8;
        if (vector && (!s || a >= n)) { CGContextRestoreGState(ctx); return; }
        if (kind == 4 || vector) {
            CGContextBeginPath(ctx);
            float p[6];
            size_t i = vector ? a : 0;
            while (i < n) {
                switch (next_segment(s, n, &i, p)) {
                    case 'M': CGContextMoveToPoint(ctx, p[0], p[1]); break;
                    case 'L': CGContextAddLineToPoint(ctx, p[0], p[1]); break;
                    case 'C': CGContextAddCurveToPoint(ctx, p[0], p[1], p[2], p[3], p[4], p[5]); break;
                    case 'Z': CGContextClosePath(ctx); break;
                    default: CGContextBeginPath(ctx); CGContextRestoreGState(ctx); return;
                }
            }
            CGContextSetLineJoin(ctx, kCGLineJoinRound);
            CGContextSetLineCap(ctx, kCGLineCapRound);
        }
        if (kind == 4) {
            ink(ctx, a);
            CGContextSetRGBStrokeColor(ctx, (b>>24)/255., ((b>>16)&255)/255., ((b>>8)&255)/255., (b&255)/255.);
            CGContextSetLineWidth(ctx, width);
            CGContextDrawPath(ctx, (b&255) && width > 0 ? kCGPathEOFillStroke : kCGPathEOFill);
        } else {
            if (!vector) {
                CGRect rect = CGRectMake(x, y, w, h);
                CGPathRef mask = CGPathCreateWithRoundedRect(rect, radius, radius, NULL);
                if (!mask) { CGContextRestoreGState(ctx); return; }
                CGContextAddPath(ctx, mask);
                CGPathRelease(mask);
            }
            if (kind >= 5 && kind <= 8 && width > 0) {
                CGContextSetLineWidth(ctx, width);
                CGContextReplacePathWithStrokedPath(ctx);
            }
            if (vector && width == 0) CGContextEOClip(ctx);
            else CGContextClip(ctx);
            if (kind == 14 && valid_pixels(s,n,a,b)) {
                CFDataRef data = CFDataCreate(NULL,(const UInt8 *)s,n);
                CGDataProviderRef provider = data ? CGDataProviderCreateWithCFData(data) : NULL;
                CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
                CGImageRef frame = provider && space ? CGImageCreate(a,b,8,32,4*a,space,
                    kCGBitmapByteOrder32Little | kCGImageAlphaPremultipliedFirst,provider,NULL,true,
                    kCGRenderingIntentDefault) : NULL;
                if (frame) {
                    SuiImagePose p = image_pose(kind,a,b,width,w,h,a,b);
                    CGContextTranslateCTM(ctx,x+p.x,y+p.y+b*p.scale);
                    CGContextScaleCTM(ctx,p.scale,-p.scale);
                    CGContextDrawImage(ctx,CGRectMake(0,0,a,b),frame);
                    CGImageRelease(frame);
                }
                if (space) CGColorSpaceRelease(space);
                if (provider) CGDataProviderRelease(provider);
                if (data) CFRelease(data);
            } else if ((kind == 1 || kind == 15) && n && n < 32768 && !memchr(s, 0, n)) {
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
                    SuiImagePose p = image_pose(kind,a,b,width,w,h,iw,ih);
                    CGContextTranslateCTM(ctx, x+w*.5, y+h*.5);
                    CGContextRotateCTM(ctx, p.angle);
                    CGContextTranslateCTM(ctx, -x-w*.5, -y-h*.5);
                    CGContextTranslateCTM(ctx, x+p.x, y+p.y+ih*p.scale);
                    CGContextScaleCTM(ctx, p.scale, -p.scale);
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
            } else if (kind >= 5 && kind <= 8) {
                uint32_t type = vector ? kind - 2 : kind;
                SuiRamp ramp;
                if (!read_ramp(s, vector ? a : n, type, &ramp)) { CGContextRestoreGState(ctx); return; }
                CGFloat colors[4 * SUI_MAX_STOPS], locations[SUI_MAX_STOPS];
                for (size_t i = 0; i < ramp.count; ++i) {
                    uint32_t c = ramp.stops[i].color;
                    locations[i] = ramp.stops[i].position;
                    colors[4*i] = (c >> 24)/255.;
                    colors[4*i+1] = ((c >> 16)&255)/255.;
                    colors[4*i+2] = ((c >> 8)&255)/255.;
                    colors[4*i+3] = (c&255)/255.;
                }
                CGColorSpaceRef space = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
                if (space) {
                    CGGradientRef gradient = CGGradientCreateWithColorComponents(space, colors, locations, ramp.count);
                    CGColorSpaceRelease(space);
                    if (gradient) {
                        const float *p = ramp.point;
                        CGGradientDrawingOptions pad = kCGGradientDrawsBeforeStartLocation | kCGGradientDrawsAfterEndLocation;
                        if (type == 5) {
                            CGContextDrawLinearGradient(ctx, gradient, CGPointMake(p[0], p[1]),
                                                        CGPointMake(p[2], p[3]), pad);
                        } else {
                            CGContextTranslateCTM(ctx, p[0], p[1]);
                            CGContextScaleCTM(ctx, p[2], p[3]);
                            CGPoint focus = CGPointMake((p[4] - p[0])/p[2], (p[5] - p[1])/p[3]);
                            CGContextDrawRadialGradient(ctx, gradient, focus, 0, CGPointZero, 1, pad);
                        }
                        CGGradientRelease(gradient);
                    }
                }
            }
        }
        CGContextRestoreGState(ctx);
    }
}
