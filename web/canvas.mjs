const utf8 = new TextDecoder("utf-8", { fatal: true });
const color = rgba => "#" + (rgba >>> 0).toString(16).padStart(8, "0");
function font(size, weight) {
    const tag = weight & 0xfffff000;
    const family = tag === 0x53551000 ? "Georgia, serif" : tag === 0x53552000 ? "monospace" : null;
    return (family ? weight & 0xfff : weight) + " " + size + "px " + (family || "system-ui, sans-serif");
}

// src/premium.blood emits absolute DIP coordinates as unaligned little-endian
// f32s. Validate every segment before committing the path to the canvas.
function vectorPath(context, bytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    let offset = 0, open = false;
    function coordinate() {
        if (offset + 4 > view.byteLength) throw new Error("Truncated vector coordinate");
        const value = view.getFloat32(offset, true);
        offset += 4;
        if (!Number.isFinite(value)) throw new Error("Non-finite vector coordinate");
        return value;
    }
    while (offset < view.byteLength) {
        const op = String.fromCharCode(view.getUint8(offset++));
        if (!open && op !== "M") throw new Error("Vector subpath must start with M");
        switch (op) {
            case "M":
                context.moveTo(coordinate(), coordinate());
                open = true;
                break;
            case "L":
                context.lineTo(coordinate(), coordinate());
                break;
            case "C":
                context.bezierCurveTo(coordinate(), coordinate(), coordinate(),
                    coordinate(), coordinate(), coordinate());
                break;
            case "Z":
                context.closePath();
                open = false;
                break;
            default: throw new Error("Unsupported vector segment " + op);
        }
    }
}

// A nonuniform canvas scale would also stretch a vector stroke. Rasterize
// this one paint into an aligned temporary surface and stroke at normal scale.
// Reuse the surface, without retaining the borrowed BLOOD bytes.
const rampSurfaces = new WeakMap();
function ellipsePattern(context, gradient, ax, ay, bx, by) {
    const {width, height} = context.canvas;
    let buffer = rampSurfaces.get(context);
    if (!buffer || buffer.width !== width || buffer.height !== height) {
        buffer = new OffscreenCanvas(width, height);
        rampSurfaces.set(context, buffer);
    }
    const transform = context.getTransform();
    const paint = buffer.getContext("2d");
    paint.resetTransform();
    paint.clearRect(0, 0, width, height);
    paint.beginPath();
    paint.rect(0, 0, width, height);
    paint.setTransform(transform);
    paint.translate(ax, ay);
    paint.scale(bx, by);
    paint.fillStyle = gradient;
    paint.fill();
    const pattern = context.createPattern(buffer, "no-repeat");
    pattern.setTransform(transform.inverse());
    return pattern;
}

function colorRamp(context, kind, x, y, w, h, bytes, radius, width, path) {
    const n = bytes.byteLength;
    if (n < 40 || n > 296 || n % 8) throw new Error("Invalid gradient length");
    const data = new DataView(bytes.buffer, bytes.byteOffset, n);
    const points = Array.from({length: 6}, (_, i) => data.getFloat32(i * 4, true));
    if (!points.every(Number.isFinite)) throw new Error("Invalid gradient point");
    const [ax, ay, bx, by, fx, fy] = points;
    let previous = 0;
    for (let i = 24; i < n; i += 8) {
        const t = data.getFloat32(i, true);
        if (!(t >= previous && t <= 1) || (i === 24 && t !== 0) || (i === n - 8 && t !== 1))
            throw new Error("Invalid gradient stop");
        previous = t;
    }
    let gradient;
    if (kind === 5) {
        if (ax === bx && ay === by) throw new Error("Invalid gradient axis");
        gradient = context.createLinearGradient(ax, ay, bx, by);
    } else {
        const dx = (fx - ax) / bx, dy = (fy - ay) / by;
        if (!(bx > 0 && by > 0 && dx * dx + dy * dy < 1)) throw new Error("Invalid gradient ellipse");
        gradient = context.createRadialGradient(dx, dy, 0, 0, 0, 1);
    }
    for (let i = 24; i < n; i += 8)
        gradient.addColorStop(data.getFloat32(i, true), color(data.getUint32(i + 4, true)));
    if (path) {
        vectorPath(context, path);
        if (width > 0) {
            context.lineWidth = width;
            context.lineJoin = context.lineCap = "round";
            context.strokeStyle = kind === 5 ? gradient : ellipsePattern(context, gradient, ax, ay, bx, by);
            context.stroke();
            return;
        }
    } else {
        // Record both edges before scaling the gradient to keep the border uniform.
        const d = width / 2;
        context.roundRect(x - d, y - d, w + width, h + width, radius > 0 ? radius + d : 0);
        if (width > 0 && width < w && width < h)
            context.roundRect(x + d, y + d, w - width, h - width, Math.max(0, radius - d));
    }
    if (kind === 6) {
        context.translate(ax, ay);
        context.scale(bx, by);
    }
    context.fillStyle = gradient;
    context.fill("evenodd");
}

export function paintPremium(context, kind, x, y, w, h, bytes, a, b, radius, width) {
    if (kind === 1) throw new Error("The Canvas host cannot load local image files");
    if (![2, 3, 4, 5, 6, 7, 8].includes(kind)) throw new Error("Unknown paint command " + kind);
    context.save();
    try {
        context.beginPath();
        if (kind === 7 || kind === 8) {
            if (a < 0 || a >= bytes.length) throw new Error("Invalid gradient path length");
            colorRamp(context, kind - 2, x, y, w, h, bytes.subarray(0, a), radius, width, bytes.subarray(a));
        } else if (kind === 5 || kind === 6) {
            colorRamp(context, kind, x, y, w, h, bytes, radius, width);
        } else if (kind === 4) {
            vectorPath(context, bytes);
            if (a & 255) {
                context.fillStyle = color(a);
                context.fill("evenodd");
            }
            if ((b & 255) && width > 0) {
                context.lineWidth = width;
                context.lineJoin = context.lineCap = "round";
                context.strokeStyle = color(b);
                context.stroke();
            }
        } else {
            const gradient = context.createLinearGradient(x, y, kind === 2 ? x + w : x, kind === 3 ? y + h : y);
            gradient.addColorStop(0, color(a));
            gradient.addColorStop(1, color(b));
            context.roundRect(x, y, w, h, radius);
            context.fillStyle = gradient;
            context.fill();
        }
    } finally {
        context.restore();
    }
}

// Imported slices belong to BLOOD. Decode them synchronously and refresh the
// memory view for every call, including after a possible WebAssembly memory.grow.
export async function createHost(bytes, context, publish) {
    const layers = [];
    let runtime, pendingNodes, state = 0, width = 0, height = 0, scale = 1;
    const slice = (ptr, len) => new Uint8Array(runtime.memory.buffer, ptr >>> 0, len >>> 0);
    const read = (ptr, len) => utf8.decode(slice(ptr, len));
    function clip(_window, x, y, w, h) {
        context.save();
        context.beginPath();
        context.rect(x, y, Math.max(0, w), Math.max(0, h));
        context.clip();
    }
    const env = {
        sui_render_install_font() { return 0; },
        sui_render_backdrop() { return 0; },
        // Canvas has no native text shaper; return 0 so BLOOD keeps the no-metrics fallback.
        sui_render_caret(_w, _h, _ptr, _len, _byte, _size, _weight, _out) { return 0; },
        sui_render_begin(_window, bg) {
            context.setTransform(scale, 0, 0, scale, 0, 0);
            context.clearRect(0, 0, width, height);
            context.fillStyle = color(bg);
            context.fillRect(0, 0, width, height);
            return 1;
        },
        sui_render_end() { return 1; },
        sui_render_box(_window, x, y, w, h, rgba, radius, stroke) {
            context.beginPath();
            context.roundRect(x, y, w, h, radius);
            if (stroke > 0) {
                context.lineWidth = stroke;
                context.strokeStyle = color(rgba);
                context.stroke();
            } else {
                context.fillStyle = color(rgba);
                context.fill();
            }
        },
        sui_render_line(_window, x, y, x2, y2, rgba, stroke) {
            context.beginPath();
            context.moveTo(x, y);
            context.lineTo(x2, y2);
            context.lineWidth = stroke;
            context.strokeStyle = color(rgba);
            context.stroke();
        },
        sui_render_clip: clip,
        sui_render_unclip() { context.restore(); },
        sui_render_premium(_window, kind, x, y, w, h, ptr, len, a, b, radius, width) {
            if (kind === 14) {
                if (a < 1 || b < 1 || a > 4096 || b > 4096 || len !== a * b * 4) return;
                const src = slice(ptr, len);
                const image = new ImageData(a, b);
                const dst = image.data;
                for (let i = 0; i < len; i += 4) {
                    const alpha = src[i + 3];
                    if (!alpha) continue;
                    dst[i] = src[i + 2] * 255 / alpha;
                    dst[i + 1] = src[i + 1] * 255 / alpha;
                    dst[i + 2] = src[i] * 255 / alpha;
                    dst[i + 3] = alpha;
                }
                const tile = new OffscreenCanvas(a, b);
                tile.getContext("2d").putImageData(image, 0, 0);
                const k = Math.max(w / a, h / b);
                context.save();
                context.beginPath();
                context.roundRect(x, y, w, h, radius);
                context.clip();
                context.drawImage(tile, x + (w - a * k) / 2, y + (h - b * k) / 2, a * k, b * k);
                context.restore();
                return;
            }
            if (kind === 11) {
                clip(_window, x, y, w, h);
                context.fillStyle = color(a);
                context.font = font(radius, b);
                context.letterSpacing = width + "px";
                context.textAlign = "left";
                context.textBaseline = "middle";
                context.fillText(read(ptr, len), x, y + h / 2);
                context.restore();
                return;
            }
            if (kind === 9 || kind === 12) {
                const canvas = new OffscreenCanvas(context.canvas.width, context.canvas.height);
                const parent = context.getTransform();
                layers.push(context);
                context = canvas.getContext("2d");
                context.setTransform(parent);
                if (kind === 9) {
                    context.translate(x, y);
                    context.scale(w, w);
                    context.translate(-x, -y);
                }
                return;
            }
            if (kind === 10 || kind === 13) {
                const layer = context.canvas;
                context = layers.pop();
                context.save();
                if (kind === 13) {
                    context.beginPath();
                    context.roundRect(x, y, w, h, radius);
                    context.clip();
                }
                context.resetTransform();
                context.globalAlpha = width;
                context.drawImage(layer, 0, 0);
                context.restore();
                return;
            }
            paintPremium(context, kind, x, y, w, h, slice(ptr, len), a, b, radius, width);
        },
        sui_render_label(window, x, y, w, h, ptr, len, size, rgba, weight) {
            clip(window, x, y, w, h);
            context.fillStyle = color(rgba);
            context.font = font(size, weight);
            context.textAlign = "left";
            context.textBaseline = "middle";
            context.fillText(read(ptr, len), x, y + h / 2);
            context.restore();
        },
        sui_render_mark(window, x, y, w, h, ptr, len, first, last, size, rgba, weight) {
            if (first < 0n || last < first || last > BigInt(len >>> 0)) return;
            clip(window, x, y, w, h);
            context.font = font(size, weight);
            context.fillStyle = color(rgba);
            const left = context.measureText(read(ptr, Number(first))).width;
            const right = context.measureText(read(ptr, Number(last))).width;
            context.fillRect(x + left, y + (h - size) / 2, first === last ? 1 : right - left, size);
            context.restore();
        },
        sui_accessibility_publish(_window, ptr, count, textPtr, length) {
            const view = new DataView(runtime.memory.buffer, ptr >>> 0, count * 32);
            const strings = read(textPtr, length).split("\0");
            if (strings.length !== count * 2 + 1 || strings.at(-1) !== "") return 0;
            const nodes = [];
            for (let i = 0; i < count; i++) {
                const start = 32 * i;
                const flags = view.getUint32(start + 12, true);
                nodes.push({
                    key: view.getBigUint64(start, true), role: view.getUint32(start + 8, true),
                    focused: Boolean(flags & 1), disabled: Boolean(flags & 2), checked: Boolean(flags & 4),
                    x: view.getFloat32(start + 16, true), y: view.getFloat32(start + 20, true),
                    width: view.getFloat32(start + 24, true), height: view.getFloat32(start + 28, true),
                    label: strings[i * 2], value: strings[i * 2 + 1]
                });
            }
            // Publishing DOM changes can synchronously dispatch focus events.
            // Wait until the outer WASM call commits its opaque state word.
            pendingNodes = nodes;
            return 1;
        }
    };
    const { instance } = await WebAssembly.instantiate(bytes, { env });
    runtime = instance.exports;
    runtime.__wasm_call_ctors?.();
    function step(kind, key = 0, modifiers = 0, x = 0, y = 0) {
        if (!(width > 0 && height > 0)) return;
        pendingNodes = undefined;
        const next = runtime.sui_web_step(state, kind, key, modifiers, x, y, width, height, scale);
        if (next === -1) throw new Error("BLOOD rejected the frame");
        state = next;
        const nodes = pendingNodes;
        pendingNodes = undefined;
        if (nodes) publish(nodes);
    }
    return {
        step,
        resize(w, h, factor = 1) {
            width = w;
            height = h;
            scale = factor;
            step(1);
        },
        memoryBytes() { return runtime.memory.buffer.byteLength; }
    };
}

// Watch the canvas in its own window, including CSS-only layout and monitor changes.
export function observeCanvasSize(canvas, host) {
    const win = canvas.ownerDocument.defaultView;
    let query, last, detached = false;
    function resize(entry) {
        if (detached) return;
        const { width, height } = entry?.contentRect ?? canvas.getBoundingClientRect();
        const scale = win.devicePixelRatio || 1;
        const pixels = entry?.devicePixelContentBoxSize?.[0];
        const w = pixels?.inlineSize ?? Math.round(width * scale);
        const h = pixels?.blockSize ?? Math.round(height * scale);
        if (last?.width === width && last.height === height && last.scale === scale &&
            canvas.width === w && canvas.height === h) return;
        last = { width, height, scale };
        if (canvas.width !== w) canvas.width = w;
        if (canvas.height !== h) canvas.height = h;
        host.resize(width, height, scale);
    }
    function watchScale() {
        query?.removeEventListener?.("change", watchScale);
        if (detached) return;
        query = win.matchMedia?.(`(resolution: ${win.devicePixelRatio || 1}dppx)`);
        query?.addEventListener?.("change", watchScale);
        resize();
    }
    const observer = win.ResizeObserver && new win.ResizeObserver(entries => resize(entries.at(-1)));
    try {
        observer?.observe(canvas, { box: "device-pixel-content-box" });
    } catch {
        observer.observe(canvas);
    }
    win.addEventListener("resize", resize);
    watchScale();
    return () => {
        detached = true;
        observer?.disconnect();
        query?.removeEventListener?.("change", watchScale);
        win.removeEventListener("resize", resize);
    };
}

// Coalesced samples may lack valid offsetX/Y. Use one padding-box origin per event.
function dispatchPointer(canvas, host, kind, event, modifiers) {
    const rect = canvas.getBoundingClientRect();
    const left = rect.left + canvas.clientLeft;
    const top = rect.top + canvas.clientTop;
    const key = event.button === 0 ? 1 : 2;
    const samples = kind === 5 && event.button === -1 && event.getCoalescedEvents?.();
    if (samples?.length) {
        for (const sample of samples) {
            host.step(kind, key, modifiers, sample.clientX - left, sample.clientY - top);
        }
    } else {
        host.step(kind, key, modifiers, event.clientX - left, event.clientY - top);
    }
}

// Lights has one pressed slot. Primary pointers of different device types can overlap.
export function bindPointer(canvas, host, modifiers, focus) {
    let active;
    canvas.onpointerdown = e => {
        if (!e.isPrimary || e.button !== 0 || active !== undefined) return;
        e.preventDefault();
        focus(e);
        active = e.pointerId;
        try { canvas.setPointerCapture(active); } catch {}
        dispatchPointer(canvas, host, 3, e, modifiers(e));
    };
    canvas.onpointermove = e => {
        if (!e.isPrimary || (active !== undefined && active !== e.pointerId)) return;
        if (e.pointerType === "touch" && active === undefined) return;
        dispatchPointer(canvas, host, 5, e, modifiers(e));
    };
    canvas.onpointerup = e => {
        if (e.pointerId !== active || e.button !== 0) return;
        active = undefined;
        // A touch release includes Leave in the same BLOOD turn.
        dispatchPointer(canvas, host, e.pointerType === "touch" ? 0x10004 : 4, e, modifiers(e));
    };
    canvas.onpointercancel = canvas.onlostpointercapture = e => {
        if (e.pointerId !== active) return;
        active = undefined;
        dispatchPointer(canvas, host, 16, e, modifiers(e));
    };
    canvas.onpointerleave = e => {
        if (!e.isPrimary || (active !== undefined && active !== e.pointerId)) return;
        if (active !== undefined && !canvas.hasPointerCapture?.(active)) canvas.onpointercancel(e);
        host.step(17);
    };
    function release() {
        if (active === undefined) return false;
        const id = active;
        active = undefined;
        if (canvas.hasPointerCapture?.(id)) canvas.releasePointerCapture(id);
        return true;
    }
    return {
        release,
        detach() {
            release();
            canvas.onpointerdown = canvas.onpointermove = canvas.onpointerup = null;
            canvas.onpointercancel = canvas.onlostpointercapture = canvas.onpointerleave = null;
        }
    };
}

// A window blur need not move DOM focus. Restore only the control that still owns it.
export function bindFocus(control, host, pointer, key, dispose) {
    const doc = control.ownerDocument;
    const win = doc.defaultView;
    let focused = false, suspended = false;
    function gain() {
        if (focused || suspended || doc.hidden || doc.activeElement !== control || !key()) return;
        focused = true;
        host.step(10, Number(key()));
    }
    function lose() {
        if (!pointer.release() && !focused) return;
        focused = false;
        host.step(11);
    }
    function visibility() {
        if (suspended) return;
        if (doc.hidden) lose();
        else if (doc.hasFocus()) gain();
    }
    function show(event) {
        if (!event.persisted) return;
        suspended = false;
        visibility();
    }
    function hide(event) {
        suspended = true;
        lose();
        if (event.persisted) return;
        win.removeEventListener("blur", lose);
        win.removeEventListener("focus", gain);
        win.removeEventListener("pagehide", hide);
        win.removeEventListener("pageshow", show);
        doc.removeEventListener("visibilitychange", visibility);
        control.onfocus = control.onblur = null;
        pointer.detach();
        dispose();
    }
    control.onfocus = gain;
    control.onblur = lose;
    win.addEventListener("blur", lose);
    win.addEventListener("focus", gain);
    win.addEventListener("pagehide", hide);
    win.addEventListener("pageshow", show);
    doc.addEventListener("visibilitychange", visibility);
    gain();
}
