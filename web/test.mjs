import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { createHost, paintPremium } from "./canvas.mjs";

const bytes = readFileSync(new URL("./out/lights.wasm", import.meta.url));
const imports = WebAssembly.Module.imports(new WebAssembly.Module(bytes));
for (const name of ["sui_render_begin", "sui_render_box", "sui_render_label", "sui_render_end",
                    "sui_accessibility_publish"]) {
    assert.ok(imports.some(item => item.module === "env" && item.name === name), name);
}
const labels = [];
const shapes = [];
let depth = 0;
let node;
const canvas = {
    save() { depth++; },
    restore() { assert.ok(depth > 0); depth--; },
    clearRect() { labels.length = shapes.length = 0; },
    setTransform(...matrix) { this.matrix = matrix; },
    beginPath() {}, rect() {}, clip() {}, stroke() {}, fill() {}, fillRect() {},
    roundRect(...rect) { shapes.push(rect); },
    fillText(text) { labels.push(text); }
};
const host = await createHost(bytes, canvas, nodes => {
    assert.equal(nodes.length, 1);
    [node] = nodes;
    assert.equal(node.key, 1n);
    assert.equal(node.role, 4);
    assert.equal(node.label, "Lights");
    assert.equal(node.value, node.checked ? "Lights on" : "Lights off");
    assert.deepEqual(labels, [node.value]);
    assert.deepEqual(shapes[0], [node.x, node.y, node.width, node.height, 13]);
    assert.equal(depth, 0);
});
host.resize(320, 200);
assert.equal(node.x, 136);
assert.equal(node.y, 104);
assert.equal(node.checked, false);
host.step(3, 1, 0, 160, 118);
host.step(4, 1, 0, 160, 118);
assert.equal(node.checked, true);
host.step(3, 1, 0, 160, 118);
host.step(16);
host.step(4, 1, 0, 160, 118);
assert.equal(node.checked, true);
host.step(10);
host.step(7, 9);
assert.equal(node.focused, true);
host.step(7, 32);
assert.equal(node.checked, false);
host.step(7, 13);
assert.equal(node.checked, true);
host.step(11);
assert.equal(node.focused, false);
host.step(14, 1);
assert.equal(node.checked, false);
host.resize(480, 300, 1.5);
assert.deepEqual(canvas.matrix, [1.5, 0, 0, 1.5, 0, 0]);
assert.equal(node.x, 216);
assert.equal(node.y, 154);
host.step(3, 1, 0, 160, 118);
host.step(4, 1, 0, 160, 118);
assert.equal(node.checked, false);
const before = host.memoryBytes();
for (let i = 0; i < 10000; i++) host.step(14, 1);
assert.equal(node.checked, false);
const after = host.memoryBytes();
console.log("WASM dispatch, semantics and Canvas commands passed.");
console.log("Linear memory bytes before and after 10,000 activations", before, after);

// Lights doesn't emit these commands. Check the shared Canvas decoder using
// the unaligned byte layout from src/premium.blood and an offset view.
const trace = [];
const paint = {
    save() { depth++; },
    restore() { depth--; },
    beginPath() {},
    createLinearGradient(...coords) {
        trace.push(["gradient", ...coords]);
        return { addColorStop(t, c) { trace.push(["stop", t, c]); } };
    },
    createRadialGradient(...coords) {
        trace.push(["radial", ...coords]);
        return { addColorStop(t, c) { trace.push(["stop", t, c]); } };
    },
    translate(...args) { trace.push(["translate", ...args]); },
    scale(...args) { trace.push(["scale", ...args]); },
    roundRect(...args) { trace.push(["round", ...args]); },
    moveTo(...args) { trace.push(["M", ...args]); },
    lineTo(...args) { trace.push(["L", ...args]); },
    bezierCurveTo(...args) { trace.push(["C", ...args]); },
    closePath() { trace.push(["Z"]); },
    fill(rule) { trace.push(rule ? ["fill", rule, this.fillStyle] : ["fill"]); },
    stroke() { trace.push(["stroke", this.strokeStyle, this.lineWidth, this.lineJoin, this.lineCap]); }
};

// The release compiler can omit commands Lights never constructs. Require the
// premium and caret imports in a real BLOOD scene and check Canvas replay.
const probeBytes = readFileSync(new URL("./out/paint_probe.wasm", import.meta.url));
const probeImports = WebAssembly.Module.imports(new WebAssembly.Module(probeBytes));
for (const name of ["sui_render_premium", "sui_render_caret"]) {
    assert.ok(probeImports.some(
        item => item.module === "env" && item.name === name && item.kind === "function"), name);
}
const probe = await createHost(probeBytes, {
    ...canvas, ...paint,
    rect(...coords) { trace.push(["rect", ...coords]); },
    clip() { trace.push(["clip", depth]); },
    measureText(text) { trace.push(["measure", text]); return { width: text.length * 7 }; },
    fillRect(...coords) { trace.push(["fillRect", this.fillStyle, ...coords]); },
    fill(rule) {
        assert.equal(typeof this.fillStyle.addColorStop, "function");
        trace.push(["fill", rule, depth]);
    },
    stroke() { trace.push(["stroke", this.strokeStyle, this.lineWidth, depth]); }
});
probe.resize(100, 64);
assert.deepEqual(trace, [
    ["fillRect", "#151928ff", 0, 0, 100, 64],
    ["rect", 0, 0, 100, 64], ["clip", 1],
    ["rect", 4, 40, 60, 20], ["clip", 2],
    ["measure", "A"], ["measure", "Aé"], ["fillRect", "#112233ff", 11, 44, 7, 12],
    ["gradient", 5, 7, 95, 37], ["stop", 0, "#ff0000ff"],
    ["stop", 0.5, "#00ff0080"], ["stop", 1, "#0000ffff"],
    ["round", 5, 7, 90, 30, 8], ["fill", "evenodd", 2],
    ["M", 4, 61], ["L", 64, 61], ["stroke", "#445566ff", 1.5, 1]
]);
assert.equal(depth, 0);
console.log("WASM clip, selection, gradient and line replay passed.");

function draw(kind, data = new Uint8Array(), a = 0xff1234ff, b = 0x44556680) {
    trace.length = 0;
    paintPremium(paint, kind, 5, 7, 90, 30, data, a | 0, b | 0, 8, 1.5);
}
for (const [kind, end] of [[2, [95, 7]], [3, [5, 37]]]) {
    draw(kind);
    assert.deepEqual(trace, [
        ["gradient", 5, 7, ...end], ["stop", 0, "#ff1234ff"], ["stop", 1, "#44556680"],
        ["round", 5, 7, 90, 30, 8], ["fill"]
    ]);
}
const stream = new Uint8Array(47).subarray(2, 46);
const view = new DataView(stream.buffer, stream.byteOffset, stream.byteLength);
const path = [["M", 1, 2], ["L", 3.5, 4], ["C", -5, 6, 7, 8, 9, 10], ["Z"]];
let cursor = 0;
for (const [op, ...coords] of path) {
    stream[cursor++] = op.charCodeAt(0);
    for (const value of coords) {
        view.setFloat32(cursor, value, true);
        cursor += 4;
    }
}
draw(4, stream);
assert.deepEqual(trace, [...path, ["fill", "evenodd", "#ff1234ff"],
    ["stroke", "#44556680", 1.5, "round", "round"]]);
draw(4, stream, 0, 0x22110000);
assert.deepEqual(trace, path);
assert.throws(() => draw(4, stream.subarray(0, 42)), /Truncated/);
assert.throws(() => draw(4, stream.subarray(9)), /subpath/);
view.setFloat32(1, Infinity, true);
assert.throws(() => draw(4, stream), /Non-finite/);
assert.throws(() => draw(1), /local image/);
assert.throws(() => draw(88), /Unknown paint/);
const ramp = new Uint8Array(49).subarray(1);
const buffer = new DataView(ramp.buffer, ramp.byteOffset, ramp.byteLength);
[40, 12, 20, 10, 30, 12].forEach((p, i) => buffer.setFloat32(4*i, p, true));
for (const [i, c] of [0xff0000ff, 0x00ff0080, 0x0000ffff].entries()) {
    buffer.setFloat32(24 + 8*i, i/2, true);
    buffer.setUint32(28 + 8*i, c, true);
}
draw(5, ramp);
assert.deepEqual(trace.slice(0, 4), [
    ["gradient", 40, 12, 20, 10], ["stop", 0, "#ff0000ff"],
    ["stop", 0.5, "#00ff0080"], ["stop", 1, "#0000ffff"]
]);
draw(6, ramp);
assert.deepEqual(trace[0], ["radial", -0.5, 0, 0, 0, 0, 1]);
assert.deepEqual(trace.slice(4, 8), [
    ["round", 4.25, 6.25, 91.5, 31.5, 8.75], ["round", 5.75, 7.75, 88.5, 28.5, 7.25],
    ["translate", 40, 12], ["scale", 20, 10]
]);
assert.deepEqual(trace[8].slice(0, 2), ["fill", "evenodd"]);
const combined = new Uint8Array(ramp.length + stream.length);
combined.set(ramp);
combined.set(stream, ramp.length);
new DataView(combined.buffer).setFloat32(ramp.length + 1, 1, true);
draw(7, combined, ramp.length);
assert.deepEqual(trace.slice(4, 8), path);
assert.equal(trace[8][0], "stroke");
assert.deepEqual(trace[8].slice(2), [1.5, "round", "round"]);
assert.throws(() => draw(8, ramp, ramp.length), /gradient path length/);
assert.throws(() => draw(6, ramp.subarray(1)), /gradient length/);
buffer.setFloat32(16, 61, true);
assert.throws(() => draw(6, ramp), /gradient ellipse/);
buffer.setFloat32(32, NaN, true);
assert.throws(() => draw(5, ramp), /gradient stop/);
buffer.setFloat32(0, Infinity, true);
assert.throws(() => draw(5, ramp), /gradient point/);
assert.equal(depth, 0);
console.log("Canvas gradients, vectors and rejected paint commands passed.");
