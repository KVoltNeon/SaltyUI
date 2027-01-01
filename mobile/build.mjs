import { copyFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { buildBridge } from "../web/build-bridge.mjs";

const mobile = fileURLToPath(new URL(".", import.meta.url));
const target = process.argv[2];
const ir = process.argv[3] === "--ir";
const outputs = new Map([
    ["ios-arm64", ["staticlib", "liblights.a"]],
    ["ios-sim-arm64", ["staticlib", "liblights.a"]],
    ["android-arm64", ["cdylib", "liblights.so"]],
    ["windows-x64", ["cdylib", "lights.dll"]]
]);
if (!outputs.has(target)) throw new Error("Select ios-arm64, ios-sim-arm64, android-arm64 or windows-x64");
const [format, name] = outputs.get(target);
const output = join(mobile, "out", target);
buildBridge(output, (work, source, build) => {
    writeFileSync(join(work, "package.blood"), `Package {
        name: "salty"
        toolchain: "0.0.30"
        src: "src"
        ffi: .Some { value: Ffi {
            symbols: ["sui_*"]
            common: Link { c_sources: ["commands.c"] }
        } }
    }`);
    for (const file of ["commands.c", "commands.h"]) copyFileSync(join(mobile, file), join(work, file));
    if (ir) writeFileSync(join(source, "mobile_probe.blood"), `namespace salty.mobile_probe
pub fn main() -> u8 {
    salty.hello.web_step(0, 1, 0, 0, 0.0, 0.0, 320.0, 200.0, 2.0).to_u8()
}
`);
    const args = ir
        ? ["salty.mobile_probe.main", "--emit", "ir", "-o", join(output, "lights.ll")]
        : [".", "--emit", format, "-o", join(output, name), "--emit-header", join(output, "lights.h")];
    build(...args, "--release", "--target", target);
});
