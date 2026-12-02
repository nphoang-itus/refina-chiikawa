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

/** Reset (F1): clear consent and pasted text. Practice state lives in screens. */
export function clearPageState(): void {
  consent = "unknown";
  pastedText = "";
  clearPracticeProgress();
  emit();
}

/** Scenarios whose consequences the user has seen; opening a different scenario
 *  afterwards shows its transfer question (F2 step 8). */
const finishedScenarios = new Set<string>();

export function markScenarioFinished(id: string): void {
  finishedScenarios.add(id);
}

export function finishedOtherScenario(id: string): boolean {
  return [...finishedScenarios].some((other) => other !== id);
}

export function clearPracticeProgress(): void {
  finishedScenarios.clear();
}
