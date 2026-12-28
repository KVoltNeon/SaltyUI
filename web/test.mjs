import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { createHost, paintPremium } from "./canvas.mjs";

const bytes = readFileSync(new URL("./out/lights.wasm", import.meta.url));
assert.ok(WebAssembly.Module.imports(new WebAssembly.Module(bytes)).some(
    item => item.module === "env" && item.name === "sui_render_premium"));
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
    roundRect(...args) { trace.push(["round", ...args]); },
    moveTo(...args) { trace.push(["M", ...args]); },
    lineTo(...args) { trace.push(["L", ...args]); },
    bezierCurveTo(...args) { trace.push(["C", ...args]); },
    closePath() { trace.push(["Z"]); },
    fill(rule) { trace.push(rule ? ["fill", rule, this.fillStyle] : ["fill"]); },
    stroke() { trace.push(["stroke", this.strokeStyle, this.lineWidth, this.lineJoin, this.lineCap]); }
};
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
assert.equal(depth, 0);
console.log("Canvas gradients, vectors and rejected paint commands passed.");
