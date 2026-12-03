/** In-memory state for this page session only (F1): never stored anywhere. */
import { useSyncExternalStore } from "react";

export type Consent = "unknown" | "accepted" | "declined";

let consent: Consent = "unknown";
let pastedText = "";
const listeners = new Set<() => void>();

function emit(): void {
  for (const listener of listeners) listener();
}

export function getConsent(): Consent {
  return consent;
}

export function setConsent(value: Consent): void {
  consent = value;
  emit();
}

export function useConsent(): Consent {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => consent,
    () => consent,
  );
}

/** The last text the user submitted, kept for “Kiểm tra lại” (F3). */
export function getPastedText(): string {
  return pastedText;
}

export function setPastedText(text: string): void {
  pastedText = text;
}

/** Reset (F1): clear consent and pasted text. Practice state lives in screens;
 *  progress lives on the server (F8). */
export function clearPageState(): void {
  consent = "unknown";
  pastedText = "";
  emit();
}
