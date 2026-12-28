import { createHost } from "./canvas.mjs";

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
    function resize() {
        const { width, height } = canvas.getBoundingClientRect();
        const scale = window.devicePixelRatio || 1;
        canvas.width = Math.round(width * scale);
        canvas.height = Math.round(height * scale);
        host.resize(width, height, scale);
    }
    function pointer(kind, e) {
        const rect = canvas.getBoundingClientRect();
        host.step(kind, e.button === 0 ? 1 : 2, modifiers(e), e.clientX - rect.x, e.clientY - rect.y);
    }
    canvas.onpointerdown = e => {
        if (!e.isPrimary || e.button !== 0) return;
        e.preventDefault();
        canvas.setPointerCapture(e.pointerId);
        const box = control.getBoundingClientRect();
        if (e.clientX >= box.left && e.clientX < box.right && e.clientY >= box.top && e.clientY < box.bottom) {
            control.focus({ preventScroll: true });
        } else {
            control.blur();
        }
        pointer(3, e);
    };
    canvas.onpointerup = e => { if (e.isPrimary && e.button === 0) pointer(4, e); };
    canvas.onpointermove = e => { if (e.isPrimary) pointer(5, e); };
    canvas.onpointercancel = e => { if (e.isPrimary) host.step(16); };
    canvas.onpointerleave = () => host.step(17);
    control.onfocus = () => { host.step(10); host.step(7, 9); };
    control.onblur = () => host.step(11);
    control.onkeydown = e => {
        if (!["Enter", " "].includes(e.key)) return;
        e.preventDefault();
        if (!e.repeat) host.step(7, e.key === " " ? 32 : 13, modifiers(e));
    };
    control.onclick = () => host.step(14, Number(target.key));
    window.addEventListener("resize", resize);
    resize();
    status.hidden = true;
}

start().catch(error => { status.textContent = error.message; });
