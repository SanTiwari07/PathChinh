import { useMemo } from "react";
import { metres, shiftedRiders } from "./lib.js";

const ZONES = [1, 2, 3, 4, 5];
const WINDOW = 3.0005; // Seconds shown either side of a shift in the replay
const GAP = 0.24; // A longer gap between samples breaks the line

/* A stored sample is [frame, seconds, across 0-1, along 0-1, vehicle type]. */
const left = (p) => p[3] * 100;
const top = (p) => 6 + p[2] * 88;

function linesFor(run, pick) {
  const shifted = shiftedRiders(run);
  const ids = pick
    ? [pick.track, ...(pick.nearby_ids ? pick.nearby_ids.split(" ").map(Number) : [])]
    : Object.keys(run.paths).map(Number);
  return ids
    .map((id) => {
      let samples = run.paths[id] || [];
      if (pick) samples = samples.filter((p) => Math.abs(p[1] - pick.seconds) <= WINDOW);
      else if (samples[0]?.[4] !== "motorcycle") samples = [];
      let before = -10;
      let d = "";
      for (const p of samples) {
        d += (p[1] - before > GAP ? "M" : "L") + left(p).toFixed(2) + " " + top(p).toFixed(2);
        before = p[1];
      }
      return { id, samples, d, strong: pick ? id === pick.track : shifted.has(id) };
    })
    .filter((line) => line.d)
    .sort((a, b) => a.strong - b.strong || a.id - b.id);
}

/** Rider paths seen from above. Travel runs left to right. Sideways distance is enlarged to fill the height. */
export function Road({ run, zone = 0, pick = null, time = null, labels = true, children }) {
  const lines = useMemo(() => linesFor(run, pick), [run, pick]);
  const size = metres(run);
  const crowded = lines.length > 60;
  return (
    <div className={"road" + (labels ? "" : " bare")}>
      <div className="lanes">
        <svg
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
          role="img"
          aria-label="Rider paths from above. Travel runs from zone 1 on the left to zone 5 on the right. Sideways distance is enlarged."
        >
          {zone > 0 && <rect className="lit" x={(zone - 1) * 20} width="20" height="100" />}
          {[20, 40, 60, 80].map((x) => (
            <path key={x} className="edge" d={`M${x} 0V100`} />
          ))}
          {lines.map((l) => (
            <path
              key={l.id}
              d={l.d}
              className={l.strong ? "shifted" : "held"}
              style={{ opacity: pick ? 1 : l.strong ? (crowded ? 0.55 : 0.9) : 0.3, strokeWidth: pick ? 3.5 : 1.6 }}
            />
          ))}
        </svg>
        {time !== null && lines.map((l) => <Vehicle key={l.id} line={l} time={time} />)}
      </div>
      {children ||
        (labels && (
          <div className="zones" aria-hidden="true">
            {ZONES.map((n) => (
              <span key={n} className={n === zone ? "on" : ""}>
                Zone {n}
              </span>
            ))}
          </div>
        ))}
      {labels && size && (
        <div className="scale" aria-hidden="true">
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <span key={i} style={{ left: i * 20 + "%" }}>
              {(size.length / 5) * i} m
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function Vehicle({ line, time }) {
  const at = line.samples.find((p) => p[1] === time);
  if (!at) return null;
  const type = at[4][0].toUpperCase() + at[4].slice(1).replace("_", "-");
  return (
    <div className={"vehicle" + (line.strong ? " rider" : "")} style={{ left: left(at) + "%", top: top(at) + "%" }}>
      <i />
      <b>{line.strong ? "Rider" : type} {line.id}</b>
    </div>
  );
}
