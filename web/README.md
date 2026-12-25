# Web interface

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

A React app. It becomes two files that need nothing else: `built/review.html` and `built/hub.html`. Both are committed, so the Rust program builds without Node.

| Command | What it does |
|---|---|
| `npm install` | Once, before the first build |
| `npm run build` | Builds both pages and puts the new interface into `demo/PathChinh.html` |
| `npm start` | Starts the Rust hub and serves both pages at http://localhost:3000. Needs `cargo build --release` first |
| `npm run dev` | The same, and rebuilds when a file in `src/` changes |

After changing the engineer page, run `cargo build --release` too, because the Rust program carries its own copy.

| File | Contents |
|---|---|
| `src/review.jsx` | Review page: menu, links, unsaved-note warning |
| `src/pages.jsx` | Home, evidence, method, device |
| `src/roads.jsx` | One road, one zone, one rider, the inspection note |
| `src/road.jsx` | The road drawing |
| `src/hub.jsx` | Engineer page |
| `src/note.js` | Rules for a valid note |
| `server.mjs` | Node server. Set `PORT`, `HUB_PORT`, `HUB_DATA` or `PATHCHINH_KEY` to change the defaults |

The server answers only this computer. To take rides from nodes on WiFi, run `pathchinh serve --host 0.0.0.0` instead.

Photographs and their licences: [`images/`](images/README.md).
