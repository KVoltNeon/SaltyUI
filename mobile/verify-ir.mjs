import { spawnSync } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const output = fileURLToPath(new URL("./out/android-arm64/", import.meta.url));
const objects = join(output, "objects");
mkdirSync(objects, { recursive: true });
const shards = join(output, "lights.ll");
const files = readdirSync(shards).filter(name => name.endsWith(".ll"));
if (files.length === 0) throw new Error("No IR shards");
let entry = false;
for (const file of files) {
    const src = join(shards, file);
    const ir = readFileSync(src, "utf8");
    if (!ir.includes('target triple = "aarch64-unknown-linux-android28"')) throw new Error(file + ": wrong target");
    entry ||= /^define .*@sui_web_step\(/m.test(ir);
    const path = join(objects, file + ".o");
    const result = spawnSync("clang", ["--target=aarch64-unknown-linux-android28", "-c", "-x", "ir", src, "-o", path], {
        stdio: "inherit"
    });
    if (result.error) throw result.error;
    if (result.status !== 0) throw new Error(file + ": failed to generate machine code");
    const obj = readFileSync(path);
    if (obj.readUInt32BE(0) !== 0x7f454c46 || obj[4] !== 2 || obj.readUInt16LE(18) !== 183) {
        throw new Error(file + ": expected AArch64 ELF64");
    }
}
if (!entry) throw new Error("Missing BLOOD step export");
console.log("Compiled", files.length, "AArch64 ELF objects, including the BLOOD step export.");
