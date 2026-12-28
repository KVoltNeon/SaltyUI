const utf8 = new TextDecoder("utf-8", { fatal: true });
const color = rgba => "#" + (rgba >>> 0).toString(16).padStart(8, "0");
const font = (size, weight) => weight + " " + size + "px system-ui, sans-serif";

// Imported slices belong to BLOOD. Decode them synchronously and refresh the
// memory view for every call, including after a possible WebAssembly memory.grow.
export async function createHost(bytes, context, publish) {
    let runtime, state = 0, width = 0, height = 0, scale = 1;
    const slice = (ptr, len) => new Uint8Array(runtime.memory.buffer, ptr >>> 0, len >>> 0);
    const read = (ptr, len) => utf8.decode(slice(ptr, len));
    function clip(_window, x, y, w, h) {
        context.save();
        context.beginPath();
        context.rect(x, y, Math.max(0, w), Math.max(0, h));
        context.clip();
    }
    const env = {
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
            publish(nodes);
            return 1;
        }
    };
    const { instance } = await WebAssembly.instantiate(bytes, { env });
    runtime = instance.exports;
    runtime.__wasm_call_ctors?.();
    function step(kind, key = 0, modifiers = 0, x = 0, y = 0) {
        if (!(width > 0 && height > 0)) return;
        const next = runtime.sui_web_step(state, kind, key, modifiers, x, y, width, height, scale);
        if (next === -1) throw new Error("BLOOD rejected the frame");
        state = next;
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
