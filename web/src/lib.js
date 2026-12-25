// Words and small rules shared by every view. No React here, so Node can test it directly.
export const NEED = { riders: 15, points: 5, p: 0.05 };
export const STATUS = {
  review: "Shifted beside traffic",
  shift_only: "Shifted, nobody close",
  no_trigger: "Held line",
};

export const count = (n) => n.toLocaleString("en-IN");
export const pct = (v) => (v === "" ? "Unavailable" : v.toFixed(1) + "%");
export const points = (v) => (v === "" ? "Unavailable" : (v > 0 ? "+" : "") + v.toFixed(1));
export const chance = (v) => (v === "" ? "Unavailable" : v < 0.001 ? "under 0.001" : v.toFixed(v < 0.1 ? 3 : 2));

export const isHit = (zone) => zone.repeat_location === "inspect video";
export const result = (zone) =>
  isHit(zone) ? "Inspect" : zone.eligible_tracks < NEED.riders ? "Too few riders" : "No signal";

export const eventKey = (e) => [e.track, e.zone, e.frame].join("/");
export const inZone = (run, zone) => run.observations.filter((e) => e.zone === zone);
export const byShiftThenTime = (a, b) =>
  (a.status === "no_trigger") - (b.status === "no_trigger") || a.seconds - b.seconds;
export const shiftedRiders = (run) =>
  new Set(run.observations.filter((e) => e.status !== "no_trigger").map((e) => e.track));

export const isSimulated = (run) => run.source === "Simulated";
export const kindOf = (run) =>
  isSimulated(run) ? "Simulated riders" : run.audit.planted ? "Real traffic, one planted hazard" : "Real traffic, no hazard labels";
export const nameOf = (run) => (run.id === "noida" ? "Noida, NDA_1, first 2 minutes" : run.title);
export const minutes = (run) =>
  run.audit.duration_s ? Math.round(run.audit.duration_s / 60) + " min" : run.id === "noida" ? "2 min" : "—";

/** Length and width of the measured rectangle in metres, or null for roads without a real scale. */
export function metres(run) {
  const b = run.audit.bounds;
  return b ? { length: Math.abs(b[1] - b[0]), width: Math.abs(b[3] - b[2]) } : null;
}
