import { copyFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { buildBridge } from "./build-bridge.mjs";

const web = fileURLToPath(new URL(".", import.meta.url));
const output = join(web, "out");
buildBridge(output, (work, source, build) => {
    copyFileSync(join(web, "package.blood.in"), join(work, "package.blood"));
    const compile = name => build(".", "--release", "--target", "wasm32-unknown-unknown",
        "--emit", "cdylib", "-o", join(output, name + ".wasm"));
    if (!compile("lights")) return;
    // Exercise the renderer separately so Lights ships without test code.
    copyFileSync(join(web, "paint_probe.blood.in"), join(source, "hello.blood"));
    compile("paint_probe");
});
