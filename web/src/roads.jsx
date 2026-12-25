import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  NEED, STATUS, byShiftThenTime, chance, count, eventKey, inZone, isHit, isSimulated, metres, nameOf, pct, points, result,
} from "./lib.js";
import { ACTIONS, methodOf, sourceOf, validateNote } from "./note.js";
import { RateBars, Table, Tick } from "./parts.jsx";
import { Road } from "./road.jsx";
import { draft, place } from "./session.js";

const num = (title) => ({ title, num: true });
const text = (title) => ({ title });

function Crumb({ run, to, label }) {
  return (
    <div className="crumb">
      <a href={"#" + to}>← {label}</a>
      <span className={"tag" + (isSimulated(run) ? " made" : "")}>
        {isSimulated(run) ? "Simulated riders" : "Real traffic, no hazard labels"}
      </span>
    </div>
  );
}

const Source = ({ run }) => (
  <p className="source">Smallest shift counted: {run.mode}. Data: {run.credit}</p>
);

/* ---------- One road ---------- */

export function Overview({ run }) {
  const [zone, setZone] = useState(0);
  const hits = run.zones.filter(isHit);
  const z = run.zones[zone - 1];
  const left = Object.entries(
    run.excluded.reduce((n, e) => ({ ...n, [e.reason]: (n[e.reason] || 0) + 1 }), {}),
  );
  let said = "Point at a zone to compare it. Select it to see the riders.";
  if (z)
    said = z.eligible_tracks
      ? `Zone ${zone}: ${z.all_shifts} of ${count(z.eligible_tracks)} matched riders shifted (${pct(z.per_100)}). The same riders shifted ${pct(z.baseline_per_100)} of the time elsewhere. ${result(z)}.`
      : `Zone ${zone}: no matched riders, so there is no rate.`;
  return (
    <>
      <Crumb run={run} to="home" label="All roads" />
      <h1>{nameOf(run)}: {hits.length ? "inspect zone " + hits.map((h) => h.zone).join(" and ") : "no zone flagged"}</h1>
      <p className="lead">
        {count(run.observed)} riders in view. {count(run.matched)} crossed at least three zones, so each can be compared with their own riding on the rest of this road.
      </p>
      <Road run={run} zone={zone}>
        <div className="zones">
          {run.zones.map((q) => (
            <button
              key={q.zone}
              data-zone={q.zone}
              className={(isHit(q) ? "hit " : "") + (q.zone === zone ? "on" : "")}
              aria-label={`Zone ${q.zone}, ${result(q)}, ${q.all_shifts} of ${q.eligible_tracks} matched riders shifted. Open zone`}
              onMouseEnter={() => setZone(q.zone)}
              onMouseLeave={() => setZone(0)}
              onFocus={() => setZone(q.zone)}
              onBlur={() => setZone(0)}
              onClick={() => { location.hash = run.id + "/" + q.zone; }}
            >
              <b>Zone {q.zone}</b>
              <span>{q.eligible_tracks ? `${q.all_shifts} of ${count(q.eligible_tracks)} shifted` : "not measured"}</span>
            </button>
          ))}
        </div>
      </Road>
      <p className="readout" id="readout">{said}</p>
      <p className="legend">
        <span><i className="shifted" /> riders who shifted</span>
        {!run.shifted_paths_only && <span><i className="held" /> riders who held their line</span>}
        <span className="end">Travel runs left to right. Sideways distance is enlarged.</span>
      </p>

      <h2>Zone by zone</h2>
      <Table
        columns={[text("Zone"), num("Matched riders"), num("Shifted"), num("Beside traffic"), num("Rate here"), num("Same riders elsewhere"), num("Difference, points"), num("Adjusted p"), text("Outcome")]}
        rows={run.zones.map((q) => ({
          key: q.zone,
          className: (isHit(q) ? "hit " : "") + (q.zone === zone ? "on" : ""),
          cells: [
            <a href={`#${run.id}/${q.zone}`}>Zone {q.zone}</a>, count(q.eligible_tracks), q.all_shifts, q.nearby_shifts,
            pct(q.per_100), pct(q.baseline_per_100), points(q.excess_pp), chance(q.p_adjusted), result(q),
          ],
        }))}
      />
      <p className="quiet">“Beside traffic” is part of “Shifted”, not extra.</p>
      {left.length > 0 && (
        <details>
          <summary>{run.excluded.length} riders left out, and why</summary>
          <Table
            columns={[text("Reason"), num("Riders")]}
            rows={left.map(([why, n]) => ({ key: why, cells: [why[0].toUpperCase() + why.slice(1), n] }))}
          />
        </details>
      )}
      <Source run={run} />
    </>
  );
}

/* ---------- One zone ---------- */

const SHOWN = 300;

function Tests({ zone: z }) {
  const tests = [
    [z.eligible_tracks >= NEED.riders, count(z.eligible_tracks), "matched riders", `${NEED.riders} or more needed`],
    [z.excess_pp !== "" && z.excess_pp >= NEED.points, points(z.excess_pp), "points above their own rate", `${NEED.points} or more needed`],
    [z.p_adjusted !== "" && z.p_adjusted <= NEED.p, chance(z.p_adjusted), "adjusted p-value", `${NEED.p} or less needed`],
  ];
  return (
    <ul className="tests" aria-label="A zone is flagged only when all three tests are met">
      {tests.map(([ok, value, label, need]) => (
        <li key={label}>
          <Tick ok={ok} />
          <b>{value}</b>
          <span>{label}<br /><small>{need}. {ok ? "Met" : "Not met"}.</small></span>
        </li>
      ))}
    </ul>
  );
}

function Sensitivity({ run, zone }) {
  if (!run.sensitivity[60]) return null;
  return (
    <>
      <h2>Does the 60 cm rule change the answer?</h2>
      <p>We fixed 60 cm before looking at the results. The other two rows show how much that choice matters.</p>
      <Table
        columns={[text("Smallest shift counted"), num("Shifted"), num("Matched riders"), num("Adjusted p"), text("Outcome")]}
        rows={[45, 60, 75].map((cm) => {
          const z = run.sensitivity[cm][zone - 1];
          return {
            key: cm + "cm", className: cm === 60 ? "chosen" : "",
            cells: [cm + " cm" + (cm === 60 ? ", used" : ""), z.all_shifts, count(z.eligible_tracks), chance(z.p_adjusted), result(z)],
          };
        })}
      />
    </>
  );
}

export function Zone({ run, zone: z }) {
  const n = z.zone;
  const here = `${run.id}/${n}`;
  const all = useMemo(() => inZone(run, n).sort(byShiftThenTime), [run, n]);
  // Returning from one of this zone's riders puts the reviewer back where they were.
  const [back] = useState(() => {
    const from = place.from.slice(1).split("/");
    return from.length > 2 && from[0] === run.id && from[1] === String(n) && place.saved?.zone === here ? place.saved : null;
  });
  const [show, setShow] = useState(back ? back.show : z.eligible_tracks > 60 && z.all_shifts ? "shift" : "matched");
  const list = useRef(null);

  useLayoutEffect(() => {
    if (!back) return;
    list.current.querySelector(`tr[data-key="${back.key}"] a`)?.focus({ preventScroll: true });
    scrollTo(0, back.scroll);
    place.restored = true;
  }, [back]);

  const rows = all.filter((e) => (show === "other" ? !e.matched : e.matched && (show === "matched" || e.status !== "no_trigger")));
  return (
    <>
      <Crumb run={run} to={run.id} label={nameOf(run)} />
      <h1>Zone {n}: {isHit(z) ? "send someone to look" : result(z).toLowerCase()}</h1>
      <Road run={run} zone={n} />
      <div className="verdict">
        <div>
          {z.eligible_tracks > 0 ? (
            <>
              <p className="lead">
                {z.all_shifts} of {count(z.eligible_tracks)} matched riders moved sideways here. {z.nearby_shifts || "None"} of them had a vehicle close by.
              </p>
              <RateBars here={z.per_100} elsewhere={z.baseline_per_100} place={"Zone " + n} />
            </>
          ) : (
            <p className="lead">No matched riders crossed this zone, so there is no rate to compare.</p>
          )}
          <a className="btn primary" href={`#${here}/note`}>Record a decision</a>
        </div>
        <Tests zone={z} />
      </div>

      <div className="listhead">
        <h2>Riders in this zone</h2>
        <label>
          Show{" "}
          <select id="filter" value={show} onChange={(e) => setShow(e.target.value)}>
            <option value="shift">Riders who shifted</option>
            <option value="matched">All matched riders</option>
            <option value="other">Riders not compared</option>
          </select>
        </label>
      </div>
      <div id="events" ref={list}>
        {show === "other" && <p>These riders crossed fewer than three zones, so they do not count towards the rate.</p>}
        {rows.length ? (
          <Table
            columns={[text("Rider"), num("Time"), text("What happened"), text("Vehicles close by"), text("")]}
            rows={rows.slice(0, SHOWN).map((e) => {
              const key = eventKey(e);
              return {
                key, className: back?.key === key ? "chosen" : "",
                cells: [
                  e.track, e.seconds.toFixed(3) + " s", STATUS[e.status], e.nearby_ids || "None",
                  run.paths[e.track] ? (
                    <a
                      className="btn"
                      aria-label={"Follow rider " + e.track}
                      href={`#${here}/${e.track}/${e.frame}`}
                      onClick={() => { place.saved = { zone: here, show, key, scroll: scrollY }; }}
                    >
                      Follow<span className="wide">&nbsp;rider {e.track}</span>
                    </a>
                  ) : "Path not stored",
                ],
              };
            })}
          />
        ) : <p>No riders match this choice.</p>}
        {rows.length > SHOWN && <p className="quiet">Showing {SHOWN} of {count(rows.length)}. The full list is in the results folder.</p>}
      </div>
      <Sensitivity run={run} zone={n} />
      <Source run={run} />
    </>
  );
}

/* ---------- One rider ---------- */

export function Replay({ run, event: e }) {
  const samples = useMemo(() => run.paths[e.track].filter((p) => Math.abs(p[1] - e.seconds) <= 3.0005), [run, e]);
  const origin = Math.max(0, samples.findIndex((p) => p[0] === e.frame));
  const last = samples.length - 1;
  const [i, setI] = useState(origin);
  const [playing, setPlaying] = useState(false);
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    if (!playing) return;
    if (i >= last) { setPlaying(false); return; }
    const wait = (samples[i + 1][1] - samples[i][1]) * (slow ? 2000 : 1000);
    const timer = setTimeout(() => setI(i + 1), wait);
    return () => clearTimeout(timer);
  }, [playing, i, slow, last, samples]);

  useEffect(() => {
    const hide = () => document.hidden && setPlaying(false);
    document.addEventListener("visibilitychange", hide);
    return () => document.removeEventListener("visibilitychange", hide);
  }, []);

  const go = (to) => { setPlaying(false); setI(to); };
  const play = () => {
    if (!playing && i === last) setI(0);
    setPlaying(!playing);
  };
  const held = e.status === "no_trigger";
  const width = metres(run)?.width;
  const moved = Math.abs(e.lateral_fraction);
  const zone = `${run.id}/${e.zone}`;
  return (
    <>
      <Crumb run={run} to={zone} label={"Zone " + e.zone} />
      <h1>Rider {e.track}: {STATUS[e.status].toLowerCase()}</h1>
      <p className="lead">
        {held
          ? "This rider did not shift here. The replay starts in the middle of the zone."
          : `Moved ${width ? (moved * width).toFixed(2) + " m" : (moved * 100).toFixed(1) + "% of the road width"} sideways at ${e.seconds.toFixed(3)} s.`}{" "}
        {e.nearby_ids ? `Vehicles close by: ${e.nearby_ids}.` : !held && "No other vehicle was close."}
        {!e.matched && " This rider is not part of the comparison."}
      </p>
      <div id="scene"><Road run={run} zone={e.zone} pick={e} time={samples[i][1]} /></div>
      <div className="player">
        <button id="play" className="primary" onClick={play}>{playing ? "Pause" : "Play"}</button>
        <output id="clock">{samples[i][1].toFixed(2)} s</output>
        <input type="range" id="scrub" min="0" max={last} value={i} aria-label="Position in the recording" onChange={(ev) => go(+ev.target.value)} />
        <div>
          <button id="prev" disabled={i === 0} onClick={() => go(i - 1)}>Step back</button>
          <button id="next" disabled={i === last} onClick={() => go(i + 1)}>Step forward</button>
          <button id="reset" onClick={() => go(origin)}>{held ? "Back to start point" : "Go to the shift"}</button>
          <button id="speed" aria-pressed={slow} onClick={() => setSlow(!slow)}>Half speed</button>
        </div>
      </div>
      <p>Drawn from recorded positions, three seconds either side. There is no video. Sideways distance is enlarged.</p>
      <a className="btn" href={`#${zone}/note`}>Record a decision</a>
      <Source run={run} />
    </>
  );
}

/* ---------- The engineer's note ---------- */

const EMPTY = { action: "collect_evidence", rationale: "", follow_up: "", alternative_evidence: "", evidence: [] };

function noteText(note, run, z) {
  return [
    `${nameOf(run)}, zone ${z.zone}`,
    isSimulated(run) ? "SIMULATED RIDERS. Not a real place." : "Real traffic without hazard labels.",
    "",
    `Screen result: ${result(z)}`,
    `${z.all_shifts} of ${z.eligible_tracks} matched riders shifted, ${z.nearby_shifts} beside traffic`,
    `Rate here ${pct(z.per_100)}, same riders elsewhere ${pct(z.baseline_per_100)}`,
    `Difference ${points(z.excess_pp)} points, adjusted p ${chance(z.p_adjusted)}`,
    `Smallest shift counted: ${run.mode}`,
    "",
    `Decision: ${ACTIONS[note.action]}`,
    `Reason: ${note.rationale || "—"}`,
    `Next: ${note.follow_up || "—"}`,
    note.evidence.length ? `Riders (rider/zone/frame): ${note.evidence.join(", ")}` : `Other evidence: ${note.alternative_evidence || "—"}`,
    "",
    note.reviewed_at,
    "A sideways movement does not prove its cause.",
    "",
    `Data: ${run.credit}`,
  ].join("\n");
}

export function Decision({ run, zone: z }) {
  const n = z.zone;
  const [form, setForm] = useState(EMPTY);
  const [stamp, setStamp] = useState(() => new Date().toISOString());
  const [message, setMessage] = useState("");

  const choices = useMemo(() => {
    const all = inZone(run, n);
    return all.filter((e) => e.status !== "no_trigger" || all.length <= 60).sort(byShiftThenTime);
  }, [run, n]);

  const change = (part) => {
    draft.dirty = true;
    setStamp(new Date().toISOString());
    setForm({ ...form, ...part });
    setMessage("");
  };
  const typed = (key) => ({ value: form[key], onChange: (e) => change({ [key]: e.target.value }) });
  const attach = (key, on) => {
    const chosen = new Set(form.evidence);
    on ? chosen.add(key) : chosen.delete(key);
    change({ evidence: choices.map(eventKey).filter((k) => chosen.has(k)) });
  };
  const make = (when) => ({
    version: 1, run: run.id, zone: n, fingerprint: run.fingerprint, source: sourceOf(run), method: methodOf(run), snapshot: z,
    action: form.action, rationale: form.rationale.trim(), follow_up: form.follow_up.trim(),
    alternative_evidence: form.alternative_evidence.trim(), reviewed_at: when, evidence: form.evidence,
  });

  const finish = (use) => {
    const note = make(new Date().toISOString());
    try {
      validateNote(note, run, z);
    } catch (problem) {
      setMessage(problem.message);
      return;
    }
    setStamp(note.reviewed_at);
    use(note);
  };
  const save = (note) => {
    const file = document.createElement("a");
    file.href = URL.createObjectURL(new Blob([JSON.stringify(note, null, 2)], { type: "application/json" }));
    file.download = `pathchinh-${run.id}-z${n}.json`;
    file.click();
    setTimeout(() => URL.revokeObjectURL(file.href), 2000);
    draft.dirty = false;
    setMessage("Saved to your downloads.");
  };
  const open = async (input) => {
    const file = input.files[0];
    if (!file) return;
    try {
      if (file.size > 262144) throw Error("This file is larger than 256 KB, so it is not a PathChinh note.");
      let note;
      try {
        note = JSON.parse(await file.text());
      } catch {
        throw Error("This file is not a PathChinh note.");
      }
      validateNote(note, run, z);
      if (!input.isConnected || (draft.dirty && !confirm("Replace this unsaved draft?"))) return;
      setForm(Object.fromEntries(Object.keys(EMPTY).map((k) => [k, note[k]])));
      setStamp(note.reviewed_at);
      draft.dirty = false;
      setMessage("Note opened.");
    } catch (problem) {
      if (input.isConnected) setMessage(problem.message + " Your draft is unchanged.");
    } finally {
      input.value = "";
    }
  };

  return (
    <>
      <Crumb run={run} to={`${run.id}/${n}`} label={"Zone " + n} />
      <h1>Zone {n}: record a decision</h1>
      <p className="lead">The screen only says where to look. The decision is yours. Save a copy before you leave, because this page keeps nothing.</p>
      <div className="desk">
        <form onSubmit={(e) => e.preventDefault()}>
          <label htmlFor="action">Decision</label>
          <select id="action" {...typed("action")}>
            {Object.entries(ACTIONS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <label htmlFor="reason">Reason</label>
          <textarea id="reason" maxLength="1500" {...typed("rationale")} />
          <label htmlFor="follow">What happens next</label>
          <textarea id="follow" maxLength="500" {...typed("follow_up")} />
          <fieldset className="choices">
            <legend>Attach riders as evidence</legend>
            <div>
              {choices.map((e) => (
                <label key={eventKey(e)}>
                  <input type="checkbox" checked={form.evidence.includes(eventKey(e))} onChange={(ev) => attach(eventKey(e), ev.target.checked)} />
                  Rider {e.track}, {e.seconds.toFixed(3)} s, {STATUS[e.status].toLowerCase()}{e.matched ? "" : ", not compared"}
                </label>
              ))}
              {!choices.length && "No riders to attach."}
            </div>
          </fieldset>
          <label htmlFor="alt">Other evidence, if you attach no rider</label>
          <textarea id="alt" maxLength="500" {...typed("alternative_evidence")} />
          <div className="actions">
            <button className="primary" type="button" id="save" onClick={() => finish(save)}>Save note</button>
            <button type="button" id="print" onClick={() => finish(() => setTimeout(() => window.print()))}>Print</button>
          </div>
          <p role="status" id="msg" className="message">{message}</p>
          <label htmlFor="load">Open a saved note for this zone</label>
          <input type="file" id="load" accept=".json" onChange={(e) => open(e.target)} />
        </form>
        <section className="sheet" aria-label="Preview">
          <h2>PathChinh inspection note</h2>
          <div id="preview">{noteText(make(stamp), run, z)}</div>
        </section>
      </div>
    </>
  );
}
