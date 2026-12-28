// Run in a fresh profile. Only the showcase files are served, on a loopback port.
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { createServer } from "node:http";
import { once } from "node:events";
import { tmpdir } from "node:os";
import { join } from "node:path";

const executable = process.env.CHROMIUM || (process.platform === "win32" ?
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" : "chromium");
const types = {
    "/": "text/html", "/lights.mjs": "text/javascript", "/canvas.mjs": "text/javascript",
    "/out/lights.wasm": "application/wasm"
};
const body = new Map(Object.keys(types).map(path => [
    path, readFileSync(new URL("." + (path === "/" ? "/index.html" : path), import.meta.url))
]));
const test = `<!doctype html><main>pending</main><iframe src="/" width="320" height="200"></iframe>
<script>
const result = document.querySelector('main');
const frame = document.querySelector('iframe');
const timer = setInterval(() => {
    const page = frame.contentDocument;
    const control = page?.querySelector('button');
    if (!control || control.hidden) return;
    clearInterval(timer);
    try {
        const ctx = page.querySelector('canvas').getContext('2d');
        const check = (on, expected) => {
            const pixel = ctx.getImageData(150, 117, 1, 1).data.join(',');
            if (control.getAttribute('aria-checked') !== String(on)) throw Error('ARIA ' + on);
            if (pixel !== expected) throw Error('Pixel ' + pixel + ' expected ' + expected);
        };
        check(false, '255,255,255,255');
        control.focus();
        control.dispatchEvent(new KeyboardEvent('keydown', {key: ' ', cancelable: true}));
        check(true, '33,173,136,255');
        control.click();
        check(false, '255,255,255,255');
        result.dataset.status = 'passed';
        result.textContent = 'Canvas pixels and accessible toggle passed';
    } catch (e) { result.textContent = e.message; }
}, 25);
</script>`;
const server = createServer((req, res) => {
    if (req.url === "/test") {
        res.writeHead(200, { "Content-Type": "text/html" });
        res.end(test);
    } else if (body.has(req.url)) {
        res.writeHead(200, { "Content-Type": types[req.url] });
        res.end(body.get(req.url));
    } else {
        res.writeHead(404).end();
    }
});
server.listen(0, "127.0.0.1");
await once(server, "listening");
const profile = mkdtempSync(join(tmpdir(), "salty-browser-test-"));
try {
    const child = spawn(executable, [
        "--headless", "--no-first-run", "--disable-background-networking", "--disable-gpu",
        "--user-data-dir=" + profile, "--force-device-scale-factor=1",
        "--virtual-time-budget=5000", "--dump-dom", "http://127.0.0.1:" + server.address().port + "/test"
    ], { windowsHide: true, timeout: 30000 });
    let output = "", errors = "";
    child.stdout.on("data", d => { output += d; });
    child.stderr.on("data", d => { errors += d; });
    const [code] = await once(child, "close");
    if (code !== 0 || !output.includes('<main data-status="passed">')) {
        throw new Error("Canvas check failed. " + output.slice(0, 260) + errors.slice(0, 250));
    }
    console.log("Headless browser passed Canvas pixel, keyboard and accessible toggle checks.");
} finally {
    server.close();
    rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
}
