// Checks the Node server: pages, the link to the hub, and that only this computer is answered.
// Run after cargo build --release: node tests/server.mjs
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { request } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const PORT = 3099, KEY = "test-engineer-key";
const data = mkdtempSync(join(tmpdir(), "pathchinh-"));
const server = spawn(process.execPath, [fileURLToPath(new URL("../web/server.mjs", import.meta.url))], {
  env: { ...process.env, PORT, HUB_PORT: 8098, PATHCHINH_KEY: KEY, HUB_DATA: data },
  stdio: ["ignore", "pipe", "inherit"],
});
const get = (path, headers = {}) =>
  new Promise((done, fail) =>
    request({ host: "127.0.0.1", port: PORT, path, headers }, (reply) => {
      let body = "";
      reply.on("data", (part) => (body += part)).on("end", () => done({ status: reply.statusCode, body }));
    }).on("error", fail).end(),
  );
try {
  await new Promise((ready, fail) => {
    server.stdout.on("data", (text) => String(text).includes("Press Ctrl+C") && ready());
    server.on("exit", () => fail(Error("The server stopped early")));
  });
  const review = await get("/");
  assert.ok(review.status === 200 && review.body.includes(`<body data-hub="/hub#${KEY}">`));
  assert.ok((await get("/hub")).body.includes("<title>PathChinh hub</title>"));
  assert.equal((await get("/api/state")).status, 401);
  assert.equal((await get("/api/state", { authorization: "Bearer " + KEY })).status, 200);
  assert.equal((await get("/", { host: "example.com" })).status, 403);
  assert.equal((await get("/../README.md")).status, 404);
  console.log("PASS: 6 server checks");
} finally {
  server.removeAllListeners("exit");
  const gone = new Promise((done) => server.on("exit", done));
  server.kill();
  await gone;
  await new Promise((done) => setTimeout(done, 500));
  rmSync(data, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
