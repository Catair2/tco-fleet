import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const args = process.argv.slice(2);
let host = "127.0.0.1";
let port = "7100";

for (let index = 0; index < args.length; index += 1) {
    const argument = args[index];
    if (argument === "--host" && args[index + 1] && !args[index + 1].startsWith("--")) {
        host = args[index + 1];
        index += 1;
    } else if (argument.startsWith("--host=")) {
        host = argument.slice(7);
    } else if (argument === "--port" && args[index + 1]) {
        port = args[index + 1];
        index += 1;
    } else if (argument.startsWith("--port=")) {
        port = argument.slice(7);
    }
}

const windowsPython = path.join(root, ".venv", "Scripts", "python.exe");
const unixPython = path.join(root, ".venv", "bin", "python");
const python = process.env.TCO_PYTHON ||
    (existsSync(windowsPython) ? windowsPython : existsSync(unixPython) ? unixPython : "python");
const child = spawn(python, ["backend/manage.py", "runserver", `${host}:${port}`], {
    cwd: root,
    stdio: "inherit",
    env: { ...process.env, PYTHONUNBUFFERED: "1" },
});

for (const signal of ["SIGINT", "SIGTERM"]) {
    process.on(signal, () => child.kill(signal));
}
child.on("error", (error) => {
    console.error(`Не удалось запустить Django: ${error.message}`);
    process.exit(1);
});
child.on("exit", (code) => process.exit(code ?? 0));
