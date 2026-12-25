// Kept in memory only, so closing the page forgets it.
/** An inspection note that has been typed but not saved. */
export const draft = { dirty: false };
/** Where the reviewer was in a zone before opening a rider, so that Back returns there. */
export const place = { from: "", saved: null, restored: false };
