import { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
import { Logo, RateBars, Table } from "./parts.jsx";

// The engineer key arrives after # in the link, so it is never sent in a web address.
if (location.hash.length > 1) {
  sessionStorage.setItem("key", location.hash.slice(1));
  history.replaceState(null, "", location.pathname);
}
// web/server.mjs serves this page at /hub, with the review page at /.
const reviewLink = location.pathname === "/hub" ? "/" : null;

async function call(path, options = {}) {
  const reply = await fetch(path, {
    ...options,
    headers: { ...options.headers, Authorization: "Bearer " + (sessionStorage.getItem("key") || "") },
  });
  if (!reply.ok) throw new Error(await reply.text());
  return reply.headers.get("content-type")?.includes("json") ? reply.json() : null;
}

const one = (v) => (v == null ? "–" : v.toFixed(1));
const flagged = (s) => s.result === "inspect video";
const live = (s) => s.latest?.outcome === "hazard";
const alarm = (s) => live(s) || flagged(s);
const name = (s) => `${s.from_m}–${s.to_m} m`;
function label(s) {
  if (live(s)) return "Hazard confirmed";
  if (flagged(s)) return "Inspect";
  if (s.latest?.outcome === "repaired" && s.result === "insufficient coverage") return "Repaired, measuring again";
  return s.result === "no signal" ? "No signal" : "Needs more riders";
}

function Sections({ sections, chosen, pick }) {
  const highest = Math.max(20, ...sections.flatMap((s) => [s.per_100 || 0, s.baseline_per_100 || 0]));
  const max = Math.ceil(highest / 20) * 20;
  const part = (v) => (100 * v) / max + "%";
  const lines = [0, max / 2, max];
  const plot = useRef(null);
  // On a narrow screen the chart scrolls sideways, so bring the chosen section into view.
  useEffect(() => {
    const button = plot.current.querySelector("[aria-pressed=true]");
    if (button) plot.current.scrollLeft = button.offsetLeft - (plot.current.clientWidth - button.offsetWidth) / 2;
  }, [chosen]);
  return (
    <figure className="sections">
      <p className="quiet">Riders per 100</p>
      <div className="plot" ref={plot} tabIndex="0" role="group" aria-label="Road sections">
        <div className="inner">
          <div className="axis" aria-hidden="true">
            {lines.map((v) => <span key={v} style={{ bottom: part(v) }}>{v}</span>)}
          </div>
          <div className="columns" style={{ gridTemplateColumns: `repeat(${sections.length}, 1fr)` }}>
            {sections.map((s) => (
              <button
                key={s.section}
                data-pick={s.section}
                className={(alarm(s) ? "hit " : "") + (chosen === s.section ? "on" : "")}
                aria-pressed={chosen === s.section}
                onClick={() => pick(s.section)}
              >
                <span className="well" aria-hidden="true">
                  {lines.map((v) => <u key={v} style={{ bottom: part(v) }} />)}
                  {s.per_100 != null && <i style={{ height: part(s.per_100) }} />}
                  {s.baseline_per_100 != null && <em style={{ bottom: part(s.baseline_per_100) }} />}
                </span>
                <b>{name(s)}</b>
                <small>{label(s)}</small>
              </button>
            ))}
          </div>
        </div>
      </div>
      <figcaption className="legend">
        <span><i className="held" /><i className="shifted" /> moved aside in this section, yellow where flagged</span>
        <span><i className="base" /> the same riders on the rest of the road</span>
      </figcaption>
    </figure>
  );
}

function luck(p) {
  if (p < 0.0001) return "below 1 in 10,000";
  return "about " + (100 * p).toFixed(p < 0.01 ? 2 : 0) + "%";
}

function Detail({ data, section: s }) {
  const last = s.latest;
  return (
    <section>
      <h2>{name(s)}</h2>
      {s.riders ? (
        <>
          <p className="lead">{s.shifted} of {s.riders} riders moved aside by 60 cm or more.</p>
          {s.per_100 != null && <RateBars here={s.per_100} elsewhere={s.baseline_per_100} place={name(s)} />}
        </>
      ) : <p className="lead">No new rides here yet.</p>}
      <p>
        {s.riders < data.riders_needed || s.p_adjusted == null
          ? `At least ${data.riders_needed} riders are needed before this section can be judged.`
          : `Chance of this many by luck: ${luck(s.p_adjusted)}, after allowing for ${data.sections.length} sections.`}
        {s.riders > 0 && ` ${s.jolts} ${s.jolts === 1 ? "rider" : "riders"} hit something here.`}
      </p>
      {last && (
        <p className="note">
          <b>{{ hazard: "Hazard confirmed", clear: "Nothing found on site", repaired: "Repaired" }[last.outcome]} by {last.by}</b>, {new Date(last.unix * 1000).toLocaleString()}. {last.note}
          {last.outcome === "repaired" && (
            <><br />Before the repair {one(last.per_100)} riders per 100 moved aside. {s.riders ? `Now ${one(s.per_100)}, from ${s.riders} riders.` : "New rides will show whether it worked."}</>
          )}
        </p>
      )}
    </section>
  );
}

function Visit({ section: s, saved }) {
  const options = [];
  if (flagged(s) && !live(s)) options.push(["hazard", "Hazard found. Warn riders"], ["clear", "Nothing found"]);
  if (live(s)) options.push(["repaired", "Repaired. Stop the warning and measure again"], ["clear", "Confirmed by mistake. Stop the warning"]);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  if (!options.length)
    return (
      <section>
        <h2>Nothing to record yet</h2>
        <p>A site visit can be recorded once the rides single out this section.</p>
      </section>
    );
  const send = async (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    setBusy(true);
    try {
      await call("/api/decisions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ section: s.section, outcome: form.get("outcome"), by: form.get("by"), note: form.get("note") }),
      });
      setProblem("");
      await saved();
    } catch (error) {
      setProblem(error.message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <section>
      <h2>Record the site visit</h2>
      <form id="answer" onSubmit={send}>
        <label htmlFor="outcome">What did you find?</label>
        <select id="outcome" name="outcome">{options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
        <label htmlFor="by">Your name</label>
        <input id="by" name="by" maxLength="80" required autoComplete="name" />
        <label htmlFor="note">What you saw</label>
        <textarea id="note" name="note" maxLength="1000" required />
        {problem && <p className="message" role="alert">{problem}</p>}
        <div className="actions"><button className="primary" disabled={busy}>Save visit</button></div>
      </form>
    </section>
  );
}

function Hub() {
  const [data, setData] = useState(null);
  const [offline, setOffline] = useState("");
  const [picked, setPicked] = useState(null);
  const [message, setMessage] = useState({ text: "", bad: false });

  const refresh = useCallback(async () => {
    try {
      const next = await call("/api/state");
      setData((old) => (JSON.stringify(old) === JSON.stringify(next) ? old : next));
      setOffline("");
    } catch (error) {
      setOffline(error instanceof TypeError ? "The hub is not answering. Is it still running?" : error.message);
    }
  }, []);
  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 2000);
    return () => clearInterval(timer);
  }, [refresh]);

  const addFiles = async (event) => {
    const input = event.target;
    let added = 0, repeated = 0;
    const refused = [];
    for (const file of input.files) {
      try {
        const reply = await call("/api/rides", { method: "POST", headers: { "Content-Type": "text/csv" }, body: await file.text() });
        reply.new ? added++ : repeated++;
      } catch (error) {
        refused.push(`${file.name}: ${error.message}`);
      }
    }
    input.value = "";
    setMessage({
      text: [added && `${added} added.`, repeated && `${repeated} already here.`, ...refused].filter(Boolean).join(" "),
      bad: refused.length > 0,
    });
    refresh();
  };

  const hits = data ? data.sections.filter(alarm) : [];
  const chosen = picked ?? hits[0]?.section ?? null;
  const section = data?.sections.find((s) => s.section === chosen);
  const heading = !data ? "" : hits.length === 1 ? "One section stands out"
    : hits.length ? `${hits.length} sections stand out`
    : data.riders < data.riders_needed ? "Collecting rides" : "No section stands out";

  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main").focus(); }}>Skip to content</a>
      <header>
        <nav aria-label="Main">
          <Logo text="PathChinh hub" />
          {reviewLink && <a href={reviewLink}>Review page</a>}
          <label className="btn" htmlFor="files">Add ride files</label>
          <input id="files" type="file" accept=".csv" multiple className="hidden" onChange={addFiles} />
        </nav>
      </header>
      <main id="main" tabIndex="-1">
        {!data ? (
          offline ? <><h1>Not connected</h1><p className="lead">{offline}</p></> : <p className="quiet">Connecting…</p>
        ) : (
          <>
            {offline && <p className="note" role="alert">{offline} The numbers below may be old.</p>}
            <p className="kind"><span className={"tag" + (data.simulated ? " made" : "")}>{data.simulated ? "Simulated rides on an invented road" : "Rides from bike nodes"}</span></p>
            <h1>{heading}</h1>
            <p className="lead">{data.title}, {data.length_m} m. {data.riders} {data.riders === 1 ? "rider" : "riders"} so far. Each counts once, with their newest ride.</p>
            <p id="status" className={"message" + (message.bad ? "" : " good")} role="status" hidden={!message.text}>{message.text}</p>
            {data.riders === 0 && (
              <div className="note">
                No rides yet. Choose <b>Add ride files</b> and select everything in the <b>demo/sample-rides</b> folder, or let a rider node send its rides.
              </div>
            )}
            <Sections sections={data.sections} chosen={chosen} pick={(n) => { setPicked(n); setMessage({ text: "", bad: false }); }} />
            {section ? (
              <div className="desk">
                <Detail data={data} section={section} />
                <Visit key={section.section + "/" + (section.latest?.unix ?? "")} section={section} saved={refresh} />
              </div>
            ) : <p className="lead pick">Choose a section to see its numbers.</p>}
            <h2>All sections</h2>
            <Table
              columns={[{ title: "Section" }, { title: "Result" }, { title: "Riders", num: true }, { title: "Moved aside per 100", num: true }, { title: "Same riders elsewhere", num: true }, { title: "Hit something", num: true }]}
              rows={data.sections.map((s) => ({
                key: s.section, className: alarm(s) ? "hit" : "",
                cells: [name(s), label(s), s.riders, one(s.per_100), one(s.baseline_per_100), s.jolts],
              }))}
            />
          </>
        )}
      </main>
      <footer><div className="foot"><p>Riders are warned only at places an engineer has confirmed on site. GPS tracks are not kept.</p></div></footer>
    </>
  );
}

createRoot(document.getElementById("root")).render(<Hub />);
