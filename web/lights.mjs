import { createHost, observeCanvasSize, bindPointer, bindFocus } from "./canvas.mjs";

const canvas = document.querySelector("canvas");
const control = document.querySelector("button");
const status = document.querySelector("output");
let target;
function publish(nodes) {
    [target] = nodes;
    control.hidden = !target;
    if (!target) return;
    control.disabled = target.disabled;
    control.setAttribute("aria-label", target.label);
    control.setAttribute("aria-checked", String(target.checked));
    const { x, y, width, height } = target;
    Object.assign(control.style, {
        left: x + "px", top: y + "px", width: width + "px", height: height + "px"
    });
}

async function start() {
    const response = await fetch("./out/lights.wasm");
    if (!response.ok) throw new Error("Run node web/build.mjs first.");
    const host = await createHost(await response.arrayBuffer(), canvas.getContext("2d"), publish);
    const modifiers = e => +e.shiftKey | ((e.ctrlKey || e.metaKey) ? 2 : 0) | (e.altKey ? 4 : 0);
    const pointer = bindPointer(canvas, host, modifiers, e => {
        const box = control.getBoundingClientRect();
        if (e.clientX >= box.left && e.clientX < box.right && e.clientY >= box.top && e.clientY < box.bottom) {
            control.focus({ preventScroll: true });
        } else {
            control.blur();
        }
    });
    control.onkeydown = e => {
        if (!["Enter", " "].includes(e.key)) return;
        e.preventDefault();
        if (!e.repeat) host.step(7, e.key === " " ? 32 : 13, modifiers(e));
    };
    control.onclick = () => host.step(14, Number(target.key));
    const detach = observeCanvasSize(canvas, host);
    bindFocus(control, host, pointer, () => target?.key, () => {
        control.onkeydown = control.onclick = null;
        detach();
    });
    status.hidden = true;
}

start().catch(error => { status.textContent = error.message; });
