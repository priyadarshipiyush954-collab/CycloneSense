import { spawnSync } from "node:child_process";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const folder = mkdtempSync(".quality-control-");
function reject(name, args, diagnostic, input) {
  const run = spawnSync(process.execPath, args, { input, encoding: "utf8", timeout: 45000 });
  if (run.error) throw run.error;
  const output = run.stdout + run.stderr;
  assert.equal(run.status, name === "types" ? 2 : 1, output);
  assert.match(output, diagnostic);
  console.log(name, "rejected with expected diagnostic, exit", run.status);
}
try {
  reject("lint", ["node_modules/eslint/bin/eslint.js", "--stdin", "--stdin-filename",
    "tests/control.mjs"], /no-undef/, "unboundControl();");
  writeFileSync(join(folder, "invalid.ts"), 'export const count: number = "unknown";');
  writeFileSync(join(folder, "tsconfig.json"), JSON.stringify({
    extends: "../tsconfig.json", include: ["invalid.ts"],
  }));
  reject("types", ["node_modules/typescript/bin/tsc", "--noEmit", "-p", folder], /TS2322/);
  reject("accessibility", ["tests/quality.mjs", "bad-button"], /AssertionError.*axe-button-name/);
  reject("component", ["tests/quality.mjs", "bad-assertion"], /AssertionError.*component-control/);
  writeFileSync(join(folder, "index.html"), '<script type="module" src="./missing-control.js"></script>');
  reject("build", ["node_modules/vite/bin/vite.js", "build", folder], /resolve.*missing-control/i);
} finally {
  rmSync(folder, { recursive: true, force: true, maxRetries: 3 });
}
