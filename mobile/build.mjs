import { spawnSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const mobile = join(root, "mobile");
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
const work = mkdtempSync(join(tmpdir(), "salty-mobile-"));
const output = join(mobile, "out", target);
const source = join(work, "src");
const env = { ...process.env };
env.BLOOD_CACHE_MAX_GB ||= "2";
delete env.BLOOD_DB;
try {
    mkdirSync(source);
    mkdirSync(output, { recursive: true });
    writeFileSync(join(work, "package.blood"), `Package {
        name: "salty"
        toolchain: "0.0.26"
        src: "src"
        ffi: .Some { value: Ffi {
            symbols: ["sui_*"]
            common: Link { c_sources: ["commands.c"] }
        } }
    }`);
    for (const file of ["commands.c", "commands.h"]) copyFileSync(join(mobile, file), join(work, file));
    for (const file of readdirSync(join(root, "src"))) {
        if (file.endsWith(".blood")) copyFileSync(join(root, "src", file), join(source, file));
    }
    const example = readFileSync(join(root, "examples", "hello.blood"), "utf8");
    const bridge = readFileSync(join(root, "web", "bridge.blood.in"), "utf8");
    if (ir) writeFileSync(join(source, "mobile_probe.blood"), `namespace salty.mobile_probe
pub fn main() -> u8 {
    salty.hello.web_step(0, 1, 0, 0, 0.0, 0.0, 320.0, 200.0, 2.0).to_u8()
}
`);
    writeFileSync(join(source, "hello.blood"), example + "\n" + bridge);
    const args = ir
        ? ["salty.mobile_probe.main", "--emit", "ir", "-o", join(output, "lights.ll")]
        : [".", "--emit", format, "-o", join(output, name), "--emit-header", join(output, "lights.h")];
    const result = spawnSync(process.env.BLOOD || "blood", [
        "build", ...args, "--release", "--target", target
    ], { cwd: work, env, stdio: "inherit" });
    if (result.error) throw result.error;
    if (result.status !== 0) process.exitCode = result.status || 1;
} finally {
    rmSync(work, { force: true, recursive: true });
}
