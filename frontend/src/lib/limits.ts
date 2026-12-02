/** Client-side mirrors of server config (backend/config/app.yaml): F3 polling. */
export const POLL_INTERVAL_MS = 2000;
/** Run deadline 90 s + recovery grace 30 s: after this the page offers a reload. */
export const STILL_RUNNING_AFTER_MS = 120_000;
export const MAX_REASON_CHARS = 1000;
