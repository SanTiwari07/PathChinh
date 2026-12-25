// One address for everything:
//   /       the review page, demo/PathChinh.html
//   /hub    the engineer page
//   /api/   passed on to the Rust hub, which this file starts
// Run: npm start            (or npm run dev, which rebuilds when a file in web/src changes)
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, watch } from "node:fs";
import { readFile } from "node:fs/promises";
import { createServer, request } from "node:http";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const PORT = Number(process.env.PORT || 3000);
const HUB_PORT = Number(process.env.HUB_PORT || 8081);
const KEY = process.env.PATHCHINH_KEY || randomBytes(16).toString("hex");
const DATA = process.env.HUB_DATA || "hub-data";
const dev = process.argv.includes("--dev");

const program = ["target/release/pathchinh.exe", "target/release/pathchinh", "demo/pathchinh.exe"].map((p) => root + p).find(existsSync);
if (!program) {
  console.error("The Rust program is not built yet. Run this in the main folder first:\n  cargo build --release");
  process.exit(1);
}

const hub = spawn(program, ["serve", "--port", String(HUB_PORT), "--data", DATA], {
  cwd: root,
  env: { ...process.env, PATHCHINH_KEY: KEY },
  stdio: ["ignore", "pipe", "inherit"],
});
hub.on("exit", (code) => {
  console.error(`The hub stopped (code ${code}). Is port ${HUB_PORT} already in use?`);
  process.exit(1);
});
process.on("exit", () => hub.kill());
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => process.exit(0));

// The review page is given the engineer link, so only answer requests addressed to this computer.
const LOCAL = new Set([`127.0.0.1:${PORT}`, `localhost:${PORT}`]);

async function review() {
  const html = await readFile(root + "demo/PathChinh.html", "utf8");
  return html.replace("<body>", `<body data-hub="/hub#${KEY}">`);
}

const server = createServer(async (req, res) => {
  if (!LOCAL.has(req.headers.host)) {
    res.writeHead(403).end("Open this page at http://localhost:" + PORT);
    return;
  }
  const path = req.url.split("?")[0];
  if (path.startsWith("/api/")) {
    const onward = request({ host: "127.0.0.1", port: HUB_PORT, path: req.url, method: req.method, headers: req.headers }, (reply) => {
      res.writeHead(reply.statusCode, reply.headers);
      reply.pipe(res);
    });
    onward.on("error", () => {
      if (!res.headersSent) res.writeHead(502, { "content-type": "text/plain" });
      res.end("The hub is not answering");
    });
    req.pipe(onward);
    return;
  }
  const page = { "/": review, "/hub": () => readFile(root + "web/built/hub.html", "utf8") }[path];
  if (!page || !["GET", "HEAD"].includes(req.method)) {
    res.writeHead(404, { "content-type": "text/plain" }).end("Not found");
    return;
  }
  try {
    const html = await page();
    res.writeHead(200, { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" }).end(html);
  } catch (error) {
    res.writeHead(500, { "content-type": "text/plain" }).end(String(error.message));
  }
});

let started = false;
hub.stdout.on("data", (text) => {
  if (started || !String(text).includes("Engineer page")) return;
  started = true;
  const node = String(text).match(/Key for nodes\s+(\S+)/)?.[1];
  server.listen(PORT, "127.0.0.1", () => {
    console.log(`Review page     http://localhost:${PORT}/`);
    console.log(`Engineer page   http://localhost:${PORT}/hub#${KEY}`);
    if (node) console.log(`Key for nodes   ${node}`);
    console.log("Press Ctrl+C to stop");
  });
});
server.on("error", (error) => {
  console.error(error.code === "EADDRINUSE" ? `Port ${PORT} is in use. Set PORT to another number.` : error.message);
  process.exit(1);
});

if (dev) {
  const { buildAll } = await import("./build.mjs");
  let timer;
  const rebuild = () => buildAll().then(() => console.log("Rebuilt. Reload the page."), (e) => console.error(e.message));
  await rebuild();
  watch(root + "web/src", () => {
    clearTimeout(timer);
    timer = setTimeout(rebuild, 100);
  });
}
