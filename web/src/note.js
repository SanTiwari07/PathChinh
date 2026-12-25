import { eventKey, inZone } from "./lib.js";

export const ACTIONS = {
  request_inspection: "Request an inspection",
  collect_evidence: "Collect more evidence",
  close_review: "Close this review",
};

const FIELDS =
  "action alternative_evidence evidence fingerprint follow_up method rationale reviewed_at run snapshot source version zone";

export const methodOf = (run) => run.method + " · " + run.mode;
export const sourceOf = (run) => run.source + " · " + run.credit;

/** Throws a plain sentence when a note is incomplete or was written for other data. */
export function validateNote(note, run, zone) {
  const same = (a, b) => Object.keys(a).length === Object.keys(b).length && Object.keys(b).every((k) => a[k] === b[k]);
  if (
    !note ||
    Object.keys(note).sort().join(" ") !== FIELDS ||
    note.version !== 1 ||
    note.run !== run.id ||
    note.zone !== zone.zone ||
    note.fingerprint !== run.fingerprint ||
    note.method !== methodOf(run) ||
    note.source !== sourceOf(run) ||
    !note.snapshot ||
    !same(note.snapshot, zone)
  )
    throw Error("This file belongs to a different road, zone or analysis.");

  const when = new Date(note.reviewed_at);
  if (
    typeof note.action !== "string" ||
    !Object.hasOwn(ACTIONS, note.action) ||
    typeof note.reviewed_at !== "string" ||
    isNaN(when) ||
    when.toISOString() !== note.reviewed_at
  )
    throw Error("The action or time in this file is not valid.");

  const known = new Set(inZone(run, zone.zone).map(eventKey));
  if (
    !Array.isArray(note.evidence) ||
    note.evidence.some((k) => !known.has(k)) ||
    new Set(note.evidence).size !== note.evidence.length
  )
    throw Error("An attached rider does not exist in this zone.");

  for (const [key, longest, needed, ask] of [
    ["rationale", 1500, true, "Write a reason for your decision."],
    ["follow_up", 500, note.action !== "close_review", "Say what happens next, or close the review."],
    ["alternative_evidence", 500, !note.evidence.length, "Attach a rider, or describe your other evidence."],
  ])
    if (typeof note[key] !== "string" || note[key].length > longest || (needed && !note[key].trim())) throw Error(ask);
}
