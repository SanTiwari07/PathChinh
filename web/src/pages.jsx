import { useState } from "react";
import { NEED, count, isHit, isSimulated, metres, minutes, nameOf, shiftedRiders } from "./lib.js";
import { Photo, PHOTOS } from "./photos.jsx";
import { LINKS, Out, Table } from "./parts.jsx";
import { Road } from "./road.jsx";

const num = (title) => ({ title, num: true });
const text = (title) => ({ title });

/** Places outside this page where anyone can check the work. */
const Checks = () => (
  <ul className="checks">
    <li>
      <Out to={LINKS.wokwi}>Run the device on Wokwi</Out>
      <span>Our firmware on a simulated ESP32, in your browser</span>
    </li>
    <li>
      <Out to={LINKS.board}>Open the circuit board files</Out>
      <span>KiCad design, order files and checks, on GitHub</span>
    </li>
    <li>
      <Out to={LINKS.hardlabs}>See our earlier board on HardLabs</Out>
      <span>The sensor board from IPDS, our previous project</span>
    </li>
    <li>
      <Out to={LINKS.github}>Read all the code on GitHub</Out>
      <span>Rust analysis, firmware, tests and results</span>
    </li>
  </ul>
);

/* ---------- Home ---------- */

function RoadRow({ run }) {
  const flagged = run.zones.filter(isHit);
  const size = metres(run);
  return (
    <li className="roadrow">
      <div>
        <h3><a href={"#" + run.id}>{nameOf(run)}</a></h3>
        <p>{count(run.observed)} riders{run.audit.duration_s || run.id === "noida" ? `, ${minutes(run)}` : ""}{size && `, ${size.length} m of road`}</p>
      </div>
      <Road run={run} labels={false} zone={flagged[0]?.zone} />
      <p className={"flag" + (flagged.length ? " hit" : "")}>
        {flagged.length ? `Zone ${flagged.map((z) => z.zone).join(", ")} flagged` : "No zone flagged"}
      </p>
      <a className="btn" href={"#" + run.id} aria-label={"Open " + nameOf(run)}>Open road</a>
    </li>
  );
}

export function Home({ site }) {
  const runs = site.order.map((id) => site.runs[id]);
  const real = runs.filter((r) => !isSimulated(r));
  const simulated = runs.filter(isSimulated);
  return (
    <>
      <section className="hero">
        <div className="sign">
          <h1>Riders steer around danger. We find where.</h1>
          <p className="lead">
            When riders who normally hold their line keep moving sideways at one place, something is there. PathChinh sends an engineer to look before someone falls.
          </p>
          <div className="actions">
            {site.runs.quiet && <a className="btn primary" href="#quiet/3">See a flagged zone</a>}
            {site.evidence && <a className="btn" href="#evidence">Does it work?</a>}
          </div>
        </div>
        <Photo name="pune">{PHOTOS.pune.place}. Not one of the roads measured below.</Photo>
      </section>

      {real.length > 0 && (
        <section>
          <h2>Real roads, seen from a drone</h2>
          <p>
            Each line is one motorcycle, drawn from its recorded positions. Yellow lines shifted sideways by 60 cm or more; the full recordings show only those. Nobody has surveyed these roads for hazards, so “no zone flagged” does not mean “safe”.
          </p>
          <ul className="roadlist">{real.map((r) => <RoadRow key={r.id} run={r} />)}</ul>
        </section>
      )}
      {simulated.length > 0 && (
        <section>
          <h2>Practice roads with known answers</h2>
          <p>Invented riders. The quiet road has a planted problem in zone 3. The busy road has none.</p>
          <ul className="roadlist">{simulated.map((r) => <RoadRow key={r.id} run={r} />)}</ul>
        </section>
      )}

      <section className="pair flip">
        <Photo name="pothole">{PHOTOS.pothole.place}.</Photo>
        <div>
          <h2>A bump sensor needs someone to hit the hole</h2>
          <p>
            Most pothole detectors wait for the impact. PathChinh reads the riders who avoided it, so the warning can come first. It does not need to know the cause: a pothole, an open drain, gravel or a parked truck all leave the same trace.
          </p>
          <p>
            Potholes were blamed for 2,385 deaths in India in 2024, by the road ministry’s figures to the Lok Sabha as reported by Outlook India and ThePrint.
          </p>
          <a className="btn" href="#method">How it decides</a>
        </div>
      </section>

      <section className="band night">
        <div className="pair wide">
          <Photo name="node">The PathChinh node. A computer picture made from our real board design. It has not been built yet.</Photo>
          <div>
            <h2>No drone? The bike can do it</h2>
            <p>
              Our own board carries an ESP32, a motion sensor and a GPS. It measures the same sideways moves from the bike itself, and beeps before places an engineer has confirmed. The parts cost about ₹1,035.
            </p>
            <a className="btn primary" href="#device">See the device</a>
          </div>
        </div>
        <h2 className="small">Check it yourself</h2>
        <Checks />
      </section>
    </>
  );
}

/* ---------- Evidence ---------- */

const METHODS = {
  "matched-v1": { name: "Method we use", className: "ours" },
  "matched-v2x": { name: "Slow-shift trial", className: "trial" },
};
const SHARES = [5, 10, 15, 20, 30];

function FoundChart({ rows }) {
  const [on, setOn] = useState(null);
  const W = 820, H = 380, L = 56, R = 150, T = 18, B = 58;
  const x = (share) => L + ((share - 5) / 25) * (W - L - R);
  const y = (part) => T + (1 - part) * (H - T - B);
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Share of planted hazards found, by share of riders who dodge. The table below has every value.">
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <path className="grid" d={`M${L} ${y(v)}H${W - R}`} />
            <text x={L - 10} y={y(v) + 5} textAnchor="end">{v * 100}%</text>
          </g>
        ))}
        {SHARES.map((v) => <text key={v} x={x(v)} y={H - B + 26} textAnchor="middle">{v}%</text>)}
        <text x={(L + W - R) / 2} y={H - 4} textAnchor="middle">Riders who dodge the hazard</text>
        {on && <path className="guide" d={`M${x(on)} ${T}V${H - B}`} />}
        {Object.entries(METHODS).map(([id, m]) => {
          const line = rows.filter((q) => q.method === id).sort((a, b) => a.share - b.share);
          const end = line[line.length - 1];
          if (!end) return null;
          return (
            <g key={id} className={m.className}>
              <polyline points={line.map((q) => x(q.share) + "," + y(q.found / q.runs)).join(" ")} />
              {line.map((q) => <circle key={q.share} cx={x(q.share)} cy={y(q.found / q.runs)} r={on === q.share ? 7 : 5} />)}
              <text className="name" x={x(end.share) + 14} y={y(end.found / end.runs) + (id === "matched-v1" ? 0 : 20)}>{m.name}</text>
            </g>
          );
        })}
        {SHARES.map((v) => (
          <rect key={v} x={x(v) - 26} y="0" width="52" height={H - B + 30} fill="transparent" onMouseEnter={() => setOn(v)} onMouseLeave={() => setOn(null)} />
        ))}
      </svg>
      {on && (
        <div className="tip" style={on > 15 ? { right: (100 * (W - x(on) + 18)) / W + "%" } : { left: (100 * (x(on) + 18)) / W + "%" }}>
          <b>{on}% of riders dodge</b>
          {rows.filter((q) => q.share === on).map((q) => (
            <span key={q.method}>{METHODS[q.method].name}: {q.found} of {q.runs}</span>
          ))}
        </div>
      )}
    </div>
  );
}

export function Evidence({ site }) {
  const rows = site.evidence.planted;
  const ours = rows.filter((q) => q.method === "matched-v1");
  const at = (share) => ours.find((q) => q.share === share);
  const total = ours.reduce((n, q) => n + q.runs, 0);
  const real = ["del4", "nda1", "nda2"].map((id) => site.runs[id]).filter(Boolean);
  const sum = (f) => real.reduce((n, r) => n + f(r), 0);
  return (
    <>
      <h1>We hid a hazard in real traffic. Was it found?</h1>
      <p className="lead">
        Yes, when enough riders avoid it. With 15% of riders dodging, the right zone was flagged in {at(15).found} of {at(15).runs} runs. With 20%, in {at(20).found} of {at(20).runs}.
      </p>
      <p>
        Real recordings have no hazard labels. So we took the real tracks, made some riders dodge one metre in a chosen zone, and ran the screen without telling it where. We did this {count(total)} times across three sites and all five zones.
      </p>
      <div className="reading">
        <FoundChart rows={rows} />
        <div>
          <p><b>At 15% and above</b>, it almost always finds the place.</p>
          <p><b>At 5%</b>, it found only {at(5).found} of {at(5).runs}. A hazard that few riders avoid will be missed.</p>
          <p><b>False alarms:</b> in {count(total)} runs it never flagged a zone that was not the hazard or the one just after it.</p>
        </div>
      </div>
      <details>
      <summary>Show every number</summary>
      <Table
        columns={[text("Method"), num("Riders who dodge"), num("Runs"), num("Correct zone found"), num("Next zone also flagged"), num("Anywhere else")]}
        rows={rows.map((q) => ({
          key: q.method + q.share,
          cells: [METHODS[q.method].name, q.share + "%", q.runs, q.found, q.next, q.elsewhere],
        }))}
      />
      </details>
      <p>
        Riders often finish returning to their line in the next zone, so it can be flagged too. Treat a flag as “here or just before”.
      </p>

      <h2>On the untouched recordings</h2>
      <p>
        {count(sum((r) => r.observed))} riders at {real.length} sites, {real.length * 5} zones, {sum((r) => r.zones.filter(isHit).length)} flagged at 60 cm. We had predicted that the side-road merge at Noida NDA_1 would stand out. It did not, and that prediction is published with the results.
      </p>
      <h2>What did not work</h2>
      <p>
        Our method misses a one-metre shift that takes 1.5 seconds or longer in simulation. We built a second detector for slow shifts. It was perfect on invented riders and worse on real ones, because ordinary lane drift looks the same. It stays out of the product.
      </p>

      <section className="pair">
        <Photo name="delhi">{PHOTOS.delhi.place}.</Photo>
        <div>
          <h2>What this does not show</h2>
          <p>Night, rain and rural roads are untested.</p>
          <p>The dodges are artificial. No engineer has checked a flagged road yet, and no crash reduction has been measured.</p>
        </div>
      </section>
    </>
  );
}

/* ---------- Method ---------- */

export function Method({ site }) {
  const example = site.runs.noida;
  const rider = example?.observations.find((e) => e.track === 97 && e.frame === 423);
  const quiet = site.runs.quiet;
  return (
    <>
      <h1>How it decides</h1>
      <p className="lead">Three checks point to a place. Then a person goes to look.</p>

      <section className="step">
        <div>
          <h2>Find sideways shifts</h2>
          <p>
            We compare where a rider was half a second ago with where they are now. If they were holding a line and then moved at least 60 cm, that is a shift. It counts whether or not another vehicle was close.
          </p>
          {rider && <p><a href="#noida/1/97/423">Replay this rider</a></p>}
        </div>
        {rider && (
          <figure>
            <Road run={example} zone={1} pick={rider} time={rider.seconds} />
            <figcaption>Rider 97 at Noida, from the drone recording.</figcaption>
          </figure>
        )}
      </section>
      <section className="step">
        <div>
          <h2>Compare riders with themselves</h2>
          <p>
            A busy road has more shifts because it has more riders. So we never count shifts alone. The road is split into five zones, and each rider in one zone is compared with the same rider in the others.
          </p>
          <p>A rider who weaves everywhere tells us about the rider. Riders who weave only here tell us about the place.</p>
        </div>
        {quiet && (
          <figure>
            <Road run={quiet} zone={3} />
            <figcaption>Simulated riders. All 20 hold their line, except in zone 3.</figcaption>
          </figure>
        )}
      </section>
      <section className="step">
        <div>
          <h2>Flag only when three tests pass</h2>
          <p>Enough riders, a clear difference, and a small chance of luck. If one is missing, there is no flag.</p>
        </div>
        <ul className="tests plain">
          <li><b>{NEED.riders}</b><span>riders or more, who each crossed at least three zones</span></li>
          <li><b>+{NEED.points}</b><span>points or more above their own average elsewhere</span></li>
          <li><b>{NEED.p}</b><span>or lower adjusted p-value, after correcting for five zones</span></li>
        </ul>
      </section>
      <section className="step">
        <div>
          <h2>A person decides</h2>
          <p>
            A flag means “look here”. It could be a pothole, a parked truck, a drain cover, a queue or a turning lane. The engineer follows individual riders, visits the place and records what is there.
          </p>
        </div>
        <ul className="tests plain said">
          <li><b>Hazard found</b><span>Bikes with a node beep before this place</span></li>
          <li><b>Nothing found</b><span>The flag is closed and nobody is warned</span></li>
          <li><b>Repaired</b><span>The warning stops and the place is measured again, to see if riders ride straight</span></li>
        </ul>
      </section>

      <h2>Assumptions that can fail</h2>
      <p>The test assumes riders act independently and that each zone gives a similar chance to shift. Groups, queues, turns and junctions can break that.</p>
      <h2>Earlier work</h2>
      <p>
        PathChinh grew out of IPDS, a pothole detector that needed a wheel to hit the hole, and SwerveTrace, the working name of the first path analysis. Here the evidence is the rider who avoided it.
      </p>
      <p className="source">
        Trajectories: Yawar Ali, K. Ramachandra Rao, Ashish Bhaskar and Niladri Chatterjee, CC BY 4.0.{" "}
        <a href="https://doi.org/10.5281/zenodo.19699810">10.5281/zenodo.19699810</a> and{" "}
        <a href="https://doi.org/10.5281/zenodo.17948345">10.5281/zenodo.17948345</a>
      </p>
    </>
  );
}

/* ---------- Device ---------- */

export function Device() {
  const row = (key, ...cells) => ({ key, cells });
  return (
    <>
      <section className="pair top">
        <div>
          <h1>A small board that feels the swerve</h1>
          <p className="lead">
            It notes where the bike moved sideways by 60 cm or more and sends the ride to the hub once parked. If an engineer has confirmed a hazard ahead, it beeps.
          </p>
          <div className="actions">
            <Out className="btn primary" to={LINKS.wokwi}>Run it on Wokwi</Out>
            <Out className="btn" to={LINKS.board}>Circuit board files</Out>
          </div>
        </div>
        <Photo name="node">
          The PathChinh node with its ESP32, motion sensor and GPS plugged in. A computer picture made from our real board design. It has not been built yet.
        </Photo>
      </section>

      <h2>What has been tested</h2>
      <Table
        columns={[text("Part"), text("State")]}
        rows={[
          row("est", "Swerve measurement", "640 of 640 simulated 1 m dodges of up to 2 s found, 4 to 12 cm off on average"),
          row("false", "False alarms", "None in 180 simulated minutes of straight, bending and rough riding"),
          row("sim", "Firmware", "Compiles for the ESP32 and runs in the Wokwi simulator"),
          row("pcb", "Circuit board", "Passes every KiCad design check: 0 errors, 0 warnings"),
          row("rig", "Built and running on real hardware", <strong>Not done yet</strong>),
          row("bike", "On a moving bike", <strong>Not done yet</strong>),
        ]}
        className="wrap"
      />

      <section className="duo">
        <Photo name="pcb">Our board before the modules are plugged in, 98 × 62 mm. Computer picture. <Out to={LINKS.board}>Design files</Out>.</Photo>
        <Photo name="wokwi">Our firmware running in the simulator on 25 December 2026. <Out to={LINKS.wokwi}>Try it on Wokwi</Out>.</Photo>
      </section>

      <h2>Check it yourself</h2>
      <Checks />

      <h2>Parts for one bike</h2>
      <Table
        columns={[text("Part"), num("Price")]}
        rows={[
          row("esp", "ESP32 DevKit, 38 pins", "₹381"),
          row("imu", "MPU6050 motion sensor", "₹235"),
          row("gps", "NEO-6M GPS with antenna", "₹269"),
          row("misc", "Buzzer, resistors, wire, box", "about ₹150"),
          row("total", <strong>Total</strong>, <strong>about ₹1,035</strong>),
        ]}
      />
      <p className="quiet">
        Shop listings seen on 25 December 2026, plus our estimate for small parts. Without circuit board, delivery or labour.
      </p>

      <h2>Limits</h2>
      <p>It cannot see swerves below 14 km/h, and stays silent while the road bends. GPS is good to a few metres, which suits 100 m sections but does not place a hazard exactly.</p>
      <p className="source">
        The sensor circuit began in our earlier project, IPDS, by Sanskar Tiwari, Swarali Bansod, Eshwari Kognole and Shruti Shinde.
      </p>
    </>
  );
}

export const Missing = () => (
  <>
    <h1>That page does not exist</h1>
    <p>The road, zone or rider in this link is not in this file.</p>
    <a className="btn primary" href="#home">See all roads</a>
  </>
);
