import { spawnSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const web = join(root, "web");
const work = mkdtempSync(join(tmpdir(), "salty-web-"));
const output = join(web, "out");
const source = join(work, "src");
const env = { ...process.env };
env.BLOOD_CACHE_MAX_GB ||= "2";
delete env.BLOOD_DB;
try {
    mkdirSync(source);
    mkdirSync(output, { recursive: true });
    copyFileSync(join(web, "package.blood.in"), join(work, "package.blood"));
    for (const file of readdirSync(join(root, "src"))) {
        if (file.endsWith(".blood")) copyFileSync(join(root, "src", file), join(source, file));
    }
    // Append inside the same file to preserve Lights' private fields and native example.
    const example = readFileSync(join(root, "examples", "hello.blood"), "utf8");
    const bridge = readFileSync(join(web, "bridge.blood.in"), "utf8");
    // A separate entry exercises the shared renderer without shipping test code in Lights.
    const probe = readFileSync(join(web, "paint_probe.blood.in"), "utf8");
    for (const [name, entry] of [["lights", example + "\n" + bridge], ["paint_probe", probe]]) {
        writeFileSync(join(source, "hello.blood"), entry);
        const result = spawnSync(process.env.BLOOD || "blood", [
            "build", ".", "--release", "--target", "wasm32-unknown-unknown",
            "--emit", "cdylib", "-o", join(output, name + ".wasm")
        ], { cwd: work, env, stdio: "inherit" });
        if (result.error) throw result.error;
        if (result.status !== 0) {
            process.exitCode = result.status || 1;
            break;
        }
    }
} finally {
    rmSync(work, { force: true, recursive: true });
}
