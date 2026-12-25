import { useEffect, useLayoutEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
import { eventKey, inZone } from "./lib.js";
import { LINKS, Logo, Out } from "./parts.jsx";
import { draft, place } from "./session.js";
import { Device, Evidence, Home, Method, Missing } from "./pages.jsx";
import { Decision, Overview, Replay, Zone } from "./roads.jsx";

const site = JSON.parse(document.getElementById("data").textContent);
// Set only by web/server.mjs, when a hub is running next to this page.
const hubLink = document.body.dataset.hub;
const LEAVE = "Leave without saving this note?";
const PAGES = { method: Method, evidence: Evidence, device: Device };

function view(hash) {
  const parts = hash.slice(1).split("/");
  const [key, zoneNo, third, frame] = parts;
  if (!key || (key === "home" && parts.length === 1)) return <Home site={site} />;
  if (Object.hasOwn(PAGES, key) && parts.length === 1) {
    const Page = PAGES[key];
    return key === "evidence" && !site.evidence ? <Missing /> : <Page site={site} />;
  }
  const run = Object.hasOwn(site.runs, key) ? site.runs[key] : null;
  if (!run) return <Missing />;
  if (parts.length === 1) return <Overview run={run} />;
  const zone = run.zones.find((z) => String(z.zone) === zoneNo);
  if (!zone) return <Missing />;
  if (parts.length === 2) return <Zone run={run} zone={zone} />;
  if (parts.length === 3 && third === "note") return <Decision run={run} zone={zone} />;
  const event = inZone(run, zone.zone).find((e) => eventKey(e) === `${third}/${zoneNo}/${frame}`);
  if (parts.length === 4 && event && run.paths[event.track]) return <Replay run={run} event={event} />;
  return <Missing />;
}

function App() {
  const [hash, setHash] = useState(location.hash);

  useEffect(() => {
    let shown = location.hash;
    const change = () => {
      if (draft.dirty && location.hash !== shown && !confirm(LEAVE)) {
        history.replaceState(null, "", shown || "#home");
        return;
      }
      draft.dirty = false;
      place.from = shown;
      shown = location.hash;
      setHash(shown);
    };
    // Ask before leaving, not during: Chrome may close a prompt that opens while the page is changing.
    const click = (event) => {
      const link = event.target.closest("a[href]");
      if (!link || !draft.dirty || link.hash === "#main" || link.hash === location.hash) return;
      if (confirm(LEAVE)) draft.dirty = false;
      else event.preventDefault();
    };
    const unload = (event) => {
      if (draft.dirty) event.preventDefault();
    };
    addEventListener("hashchange", change);
    document.addEventListener("click", click, true);
    addEventListener("beforeunload", unload);
    return () => {
      removeEventListener("hashchange", change);
      document.removeEventListener("click", click, true);
      removeEventListener("beforeunload", unload);
    };
  }, []);

  useLayoutEffect(() => {
    const main = document.getElementById("main");
    document.title = main.querySelector("h1").textContent + " · PathChinh";
    if (place.restored) place.restored = false;
    else {
      main.focus({ preventScroll: true });
      scrollTo(0, 0);
    }
  }, [hash]);

  const key = hash.slice(1).split("/")[0];
  const nav = (id, label) => (
    <a href={"#" + id} data-nav={id} aria-current={(Object.hasOwn(PAGES, key) ? key : "home") === id ? "page" : undefined}>{label}</a>
  );
  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main").focus(); }}>Skip to content</a>
      <header>
        <nav aria-label="Main">
          <Logo href="#home" />
          {nav("home", "Roads")}
          {site.evidence && nav("evidence", "Evidence")}
          {nav("method", "Method")}
          {nav("device", "Device")}
          {hubLink && <a className="btn" href={hubLink}>Open the hub</a>}
        </nav>
      </header>
      <main id="main" tabIndex="-1" key={hash}>{view(hash)}</main>
      <footer>
        <div className="foot">
          <div>
            <p><b>PathChinh</b>, by Shambhavi Patil and Sanskar Tiwari, Pune Institute of Computer Technology.</p>
            <p>Road Safety Innovation Challenge 2027, theme 02. This page works offline. Nothing you type leaves it.</p>
          </div>
          <ul>
            <li><Out to={LINKS.wokwi}>Wokwi simulation</Out></li>
            <li><Out to={LINKS.board}>Circuit board</Out></li>
            <li><Out to={LINKS.hardlabs}>HardLabs, earlier board</Out></li>
            <li><Out to={LINKS.github}>GitHub</Out></li>
          </ul>
        </div>
      </footer>
    </>
  );
}

history.scrollRestoration = "manual";
createRoot(document.getElementById("root")).render(<App />);
