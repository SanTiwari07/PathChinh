"use strict";
// The engineer key arrives after # in the link, so it is never sent in a web address.
if (location.hash.length > 1) {
  sessionStorage.setItem("key", location.hash.slice(1));
  history.replaceState(null, "", "/");
}
const main = document.getElementById("main");
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const num = v => (v == null ? "–" : v.toFixed(1));
const call = async (path, options = {}) => {
  const r = await fetch(path, { ...options, headers: { ...options.headers, Authorization: "Bearer " + (sessionStorage.getItem("key") || "") } });
  if (!r.ok) throw new Error(await r.text());
  return r.headers.get("content-type")?.includes("json") ? r.json() : null;
};
let state = null, chosen = null, shown = "", message = "";

const live = s => s.latest?.outcome === "hazard";
const label = s =>
  live(s) ? "Hazard confirmed" : s.result === "inspect video" ? "Inspect" : s.latest?.outcome === "repaired" && s.result === "insufficient coverage" ? "Repaired, measuring again" : s.result === "no signal" ? "No signal" : "Needs more riders";
const alarm = s => live(s) || s.result === "inspect video";

function road(d) {
  const w = 1200, n = d.sections.length, step = w / n;
  const marks = d.sections.map((s, i) => {
    const height = s.per_100 == null ? 0 : Math.min(1, s.per_100 / 60) * 130;
    const x = i * step + step / 2;
    return `<rect x="${x - 17}" y="${214 - height}" width="34" height="${height}" rx="4" fill="${alarm(s) ? "#f0b45a" : "#7fb59d"}"/>`
      + (s.baseline_per_100 == null ? "" : `<path d="M${x - 27} ${214 - Math.min(1, s.baseline_per_100 / 60) * 130}h54" stroke="#fff" stroke-width="3"/>`);
  }).join("");
  return `<div class="road wide"><div><svg viewBox="0 0 ${w} 240" preserveAspectRatio="none" aria-hidden="true"><path d="M0 214H${w}" stroke="#ffffff66"/>${marks}</svg>
<div class="strips" style="grid-template-columns:repeat(${n},1fr)">${d.sections.map(s => `<button data-pick="${s.section}" class="${alarm(s) ? "hit" : ""}${chosen === s.section ? " on" : ""}" aria-pressed="${chosen === s.section}">${s.from_m}–${s.to_m} m<span>${label(s)}</span></button>`).join("")}</div></div></div>
<p class="quiet readout">Bar: riders per 100 who moved aside here. White line: the same riders on the rest of this road.</p>`;
}

function detail(d) {
  const s = d.sections.find(x => x.section === chosen);
  if (!s) return `<p>Choose a section to see its numbers and record a site visit.</p>`;
  const last = s.latest, can = [];
  if (s.result === "inspect video" && !live(s)) can.push(["hazard", "Hazard found. Warn riders"], ["clear", "Nothing found"]);
  if (live(s)) can.push(["repaired", "Repaired. Stop the warning and measure again"], ["clear", "Confirmed by mistake. Stop the warning"]);
  return `<div class="split"><section class="pad"><h3>${s.from_m}–${s.to_m} m</h3>
<p>${!s.riders ? "No new rides here yet." : `${s.riders} riders compared. ${s.shifted} moved aside by 60 cm or more, ${num(s.per_100)} per 100. The same riders did this ${num(s.baseline_per_100)} times per 100 on the rest of the road.`}</p>
<p>${s.riders < d.riders_needed ? `At least ${d.riders_needed} riders are needed before this section can be judged.` : `Chance of this many by luck: ${s.p_adjusted < 0.0001 ? "below 1 in 10,000" : "about " + (100 * s.p_adjusted).toFixed(s.p_adjusted < 0.01 ? 2 : 0) + "%"}, after allowing for ${d.sections.length} sections.`}</p>
${s.riders ? `<p>${s.jolts} riders hit something here.</p>` : ""}
${last ? `<p class="note">${{ hazard: "Hazard confirmed", clear: "Nothing found on site", repaired: "Repaired" }[last.outcome]} by ${esc(last.by)}, ${new Date(last.unix * 1000).toLocaleString()}. ${esc(last.note)}${last.outcome === "repaired" ? `<br>Before the repair ${num(last.per_100)} riders per 100 moved aside. ${s.riders ? `Now ${num(s.per_100)}, from ${s.riders} riders.` : "New rides will show whether it worked."}` : ""}</p>` : ""}</section>
<section class="pad">${can.length ? `<h3>Record the site visit</h3><form id="answer"><label for="outcome">What did you find?</label><select id="outcome">${can.map(([v, t]) => `<option value="${v}">${t}</option>`).join("")}</select>
<label for="by">Your name</label><input id="by" maxlength="80" required style="width:100%"><label for="note">What you saw</label><textarea id="note" maxlength="1000" required></textarea>
<div class="actions"><button class="primary">Save</button></div></form>` : `<h3>Nothing to record yet</h3><p>A site visit can be recorded once the rides single out this section.</p>`}</section></div>`;
}

function draw() {
  const d = state, flagged = d.sections.filter(alarm);
  main.innerHTML = `<p>${d.simulated ? '<span class="tag made">Simulated rides on an invented road</span>' : '<span class="tag">Rides from bike nodes</span>'}</p>
<h1>${flagged.length ? `${flagged.length === 1 ? "One section stands" : flagged.length + " sections stand"} out` : d.riders < d.riders_needed ? "Collecting rides" : "No section stands out"}</h1>
<p>${esc(d.title)}, ${d.length_m} m. ${d.riders} ${d.riders === 1 ? "rider" : "riders"} so far; each counts once, with their newest ride.</p>
<p class="error" role="status"${message ? "" : " hidden"}>${esc(message)}</p>${road(d)}<div id="detail">${detail(d)}</div>
<h2>All sections</h2><div class="scroll"><table><thead><tr><th>Section</th><th>Result</th><th class="num">Riders</th><th class="num">Moved aside per 100</th><th class="num">Same riders elsewhere</th><th class="num">Hit something</th></tr></thead><tbody>
${d.sections.map(s => `<tr class="${alarm(s) ? "hit" : ""}"><td>${s.from_m}–${s.to_m} m</td><td>${label(s)}</td><td class="num">${s.riders}</td><td class="num">${num(s.per_100)}</td><td class="num">${num(s.baseline_per_100)}</td><td class="num">${s.jolts}</td></tr>`).join("")}</tbody></table></div>`;
}

async function refresh(force) {
  try {
    const next = await call("/api/state"), text = JSON.stringify(next);
    // Do not wipe a form someone is filling in.
    if (!force && (text === shown || main.querySelector("form :focus") || main.querySelector("#note")?.value || main.querySelector("#by")?.value)) return;
    state = next;
    shown = text;
    draw();
  } catch (e) {
    if (!state) main.innerHTML = `<h1>Not connected</h1><p>${esc(e.message)}</p>`;
  }
}

main.addEventListener("click", e => {
  const b = e.target.closest("[data-pick]");
  if (!b) return;
  chosen = +b.dataset.pick;
  message = "";
  draw();
  main.querySelector(`[data-pick="${chosen}"]`).focus();
});
main.addEventListener("submit", async e => {
  e.preventDefault();
  const value = id => document.getElementById(id).value;
  try {
    await call("/api/decisions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ section: chosen, outcome: value("outcome"), by: value("by"), note: value("note") }) });
    message = "";
    refresh(true);
  } catch (x) {
    message = x.message;
    const box = main.querySelector(".error");
    box.textContent = message;
    box.hidden = false;
  }
});
document.getElementById("files").addEventListener("change", async e => {
  let added = 0, repeated = 0;
  const refused = [];
  for (const f of e.target.files) {
    try {
      (await call("/api/rides", { method: "POST", headers: { "Content-Type": "text/csv" }, body: await f.text() })).new ? added++ : repeated++;
    } catch (x) {
      refused.push(`${f.name}: ${x.message}`);
    }
  }
  e.target.value = "";
  message = [added && `${added} added.`, repeated && `${repeated} already here.`, ...refused].filter(Boolean).join(" ");
  refresh(true);
});
refresh(true);
setInterval(refresh, 2000);
