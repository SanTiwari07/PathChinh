// Bundles the React app into two self-contained pages:
//   web/built/review.html  the review page, with a slot where the Rust program puts the analysis
//   web/built/hub.html     the engineer page, built into the Rust program
// It then puts the new interface into demo/PathChinh.html, keeping the analysis already in it.
import { build } from "esbuild";
import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = new URL("../", import.meta.url);
const SLOT = "@@data@@";

async function bundle(entry) {
  const result = await build({
    entryPoints: [fileURLToPath(new URL(`src/${entry}.jsx`, import.meta.url))],
    outdir: "out",
    write: false,
    bundle: true,
    minify: true,
    jsx: "automatic",
    target: "es2022",
    legalComments: "none",
    define: { "process.env.NODE_ENV": '"production"' },
    loader: { ".webp": "dataurl", ".woff2": "dataurl" },
  });
  const text = (ending) => result.outputFiles.find((f) => f.path.endsWith(ending)).text;
  return { js: text(".js"), css: text(".css") };
}

const page = ({ title, connect, js, css, data }) => `<!doctype html>
<html lang="en">
<head>
<!-- Made by web/build.mjs from web/src. Do not edit here. -->
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:; connect-src ${connect}; base-uri 'none'; form-action 'none'">
<title>${title}</title>
<style>${css}</style>
</head>
<body>
<div id="root"></div>
<noscript>Turn on JavaScript to open this page. The same results are in the results folder as CSV files.</noscript>
${data ? `<script type="application/json" id="data">${SLOT}</script>\n` : ""}<script>${js}</script>
</body>
</html>
`;

export async function buildAll() {
  const [review, hub] = await Promise.all([bundle("review"), bundle("hub")]);
  const template = page({ title: "PathChinh", connect: "'none'", data: true, ...review });
  if (template.split(SLOT).length !== 2) throw new Error("The review page must have exactly one data slot");
  await writeFile(new URL("web/built/review.html", root), template);
  await writeFile(new URL("web/built/hub.html", root), page({ title: "PathChinh hub", connect: "'self'", data: false, ...hub }));

  const finished = new URL("demo/PathChinh.html", root);
  const analysis = (await readFile(finished, "utf8")).match(/id="data">(.+?)<\/script>/s)[1];
  await writeFile(finished, template.replace(SLOT, () => analysis));
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  await buildAll();
  console.log("Built web/built/review.html, web/built/hub.html and demo/PathChinh.html");
}
