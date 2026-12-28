import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { createHost } from "./canvas.mjs";

const bytes = readFileSync(new URL("./out/lights.wasm", import.meta.url));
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
