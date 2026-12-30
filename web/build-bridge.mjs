// Both targets compile Lights with the same private fields and shared bridge.
import { spawnSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));

export function buildBridge(output, prepare) {
    const env = { ...process.env };
    if (env.BLOOD_CACHE_MAX_GB !== "1") env.BLOOD_CACHE_MAX_GB = "2";
    delete env.BLOOD_DB;
    const work = mkdtempSync(join(tmpdir(), "salty-bridge-"));
    const source = join(work, "src");
    try {
        mkdirSync(source);
        mkdirSync(output, { recursive: true });
        for (const file of readdirSync(join(root, "src"))) {
            if (file.endsWith(".blood")) copyFileSync(join(root, "src", file), join(source, file));
        }
        const example = readFileSync(join(root, "examples", "hello.blood"), "utf8");
        const bridge = readFileSync(join(root, "web", "bridge.blood.in"), "utf8");
        writeFileSync(join(source, "hello.blood"), example + "\n" + bridge);
        prepare(work, source, (...args) => {
            const result = spawnSync(env.BLOOD || "blood", ["build", ...args], { cwd: work, env, stdio: "inherit" });
            if (result.error) throw result.error;
            if (result.status !== 0) process.exitCode = result.status || 1;
            return result.status === 0;
        });
    } finally {
        rmSync(work, { force: true, recursive: true });
    }
}
