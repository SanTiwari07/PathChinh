# How the parts fit

**Demo video:** [watch on Google Drive](https://drive.google.com/file/d/1Q6tqXu3xvljrSMaBh_DOL3H36gjYQQhk/view?usp=sharing), 1 min 55 s.

```mermaid
flowchart LR
  V[Camera or drone tracks, CSV] --> C[pathchinh analyse]
  N[Rider node, ESP32] -- ride file --> H[pathchinh serve]
  C --> S[Matched-rider screen]
  H --> S
  S --> R[Offline review page]
  S --> E[Engineer page]
  E -- confirmed hazards only --> N
```

| Part | Language | Where |
|---|---|---|
| Screen, detectors, ride matching, simulator | Rust | `crates/pathchinh-core` |
| Command line tool and hub server | Rust | `crates/pathchinh` |
| Review page and engineer page | React, bundled by esbuild into two single files | `web/src`, built into `web/built/` |
| Local web server that joins the pages and the hub | Node.js, no packages | `web/server.mjs` |
| Rider node | C++ | `hardware/rider-node` |
| First version of the analysis, kept unchanged as the answer key | Python | `tests/reference/` |

## Checks that keep it honest

- The Rust code must give the same text output as the Python version on every fixture, down to the last decimal. `cargo test` checks this.
- Every result carries a SHA-256 fingerprint of its data and settings. An inspection note only opens on the data it was written for.
- The offline page makes no network requests. A browser test checks this.
- Simulated and real rides cannot share a road in the hub. It refuses a ride that does not match.

## Privacy and access

- The hub keeps yes/no answers per section, not GPS tracks. A node name is a label such as `node-01`, not a person.
- Nodes and engineers have different keys. A node can send rides. It cannot read results or confirm a hazard.
- One rider counts once per road, however many rides they send.
- Traffic is plain HTTP, for a trusted local network. A public pilot needs HTTPS and key rotation.
