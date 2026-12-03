import { useEffect, useSyncExternalStore } from "react";

/**
 * The guided tour of “Thử trước khi đầu tư” (F1 Walkthrough). State lives in
 * memory only: nothing is stored in the browser or sent to the server.
 */
export type TourPart = "path" | "event" | "lesson";

export interface TourStep {
  /** Copy key part: `tour.<part>.<id>.{title,body}`. */
  id: string;
  /** `data-tour` value of the element the step explains, if any. */
  target?: string;
  /** Event stage the step belongs to (event part only). */
  stage?: string;
  /** Skipped when its target is not on the screen. */
  optional?: boolean;
  /** Shows the order process diagram. */
  diagram?: boolean;
}

export const TOUR_STEPS: Record<TourPart, readonly TourStep[]> = {
  path: [
    { id: "intro" },
    { id: "suggestion", target: "path-suggestion", optional: true },
    { id: "lessons", target: "path-lessons" },
    { id: "events", target: "path-events" },
    { id: "generated", target: "path-generated" },
    { id: "order_level", target: "path-order-level" },
    { id: "mastery", target: "path-mastery" },
    { id: "saved", target: "path-saved" },
    { id: "glossary", target: "glossary-button" },
    { id: "start" },
  ],
  event: [
    { id: "intro", stage: "read" },
    { id: "title", target: "page-title", stage: "read" },
    { id: "sources", target: "event-sources", stage: "read" },
    { id: "chart", target: "event-chart", stage: "read" },
    { id: "stepper", target: "event-stepper", stage: "read" },
    { id: "start", target: "event-start", stage: "read" },
    { id: "budget", target: "event-budget", stage: "order" },
    { id: "choice", target: "event-choice", stage: "order" },
    { id: "order", target: "event-order", stage: "order" },
    { id: "process", target: "event-order", stage: "order", diagram: true },
    { id: "more", target: "event-more", stage: "order", optional: true },
    { id: "place", target: "event-place", stage: "order" },
    { id: "fill", target: "event-fill", stage: "sell", optional: true },
    { id: "sell", target: "event-sell", stage: "sell", optional: true },
    { id: "result", target: "event-result", stage: "result" },
    { id: "reason", target: "event-reason", stage: "result" },
    { id: "lesson", target: "event-lesson", stage: "result" },
    { id: "reflection", target: "event-reflection", stage: "reflect" },
    { id: "next", target: "event-next", stage: "reflect" },
  ],
  lesson: [
    { id: "label", target: "lesson-label" },
    { id: "body", target: "lesson-body" },
    { id: "quiz", target: "lesson-quiz" },
    { id: "mastery", target: "lesson-mastery", optional: true },
    { id: "done" },
  ],
};

interface TourState {
  active: boolean;
  part: TourPart;
  index: number;
  /** The screen the user is on, so “Xem hướng dẫn” opens at its step. */
  screen: { part: TourPart; stage?: string } | null;
  offerDismissed: boolean;
}

let state: TourState = {
  active: false,
  part: "path",
  index: 0,
  screen: null,
  offerDismissed: false,
};
const listeners = new Set<() => void>();

function set(next: Partial<TourState>): void {
  state = { ...state, ...next };
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useTour(): TourState {
  return useSyncExternalStore(
    subscribe,
    () => state,
    () => state,
  );
}

/** Index of the first step for a part and, on the event screen, a stage. */
export function firstStep(part: TourPart, stage?: string): number {
  if (!stage) return 0;
  const index = TOUR_STEPS[part].findIndex(
    (step) => !step.stage || step.stage === stage,
  );
  return Math.max(index, 0);
}

/** Steps of the current stage (all steps when the part has no stages). */
export function stageSteps(part: TourPart, stage?: string): number[] {
  return TOUR_STEPS[part].flatMap((step, index) =>
    !step.stage || step.stage === stage ? [index] : [],
  );
}

export const tour = {
  start(part: TourPart, stage?: string): void {
    set({ active: true, part, index: firstStep(part, stage) });
  },
  /** Reopen at the step for the screen the user is on. */
  reopen(): void {
    const screen = state.screen ?? { part: "path" as const };
    tour.start(screen.part, screen.stage);
  },
  go(index: number): void {
    set({ index });
  },
  close(): void {
    set({ active: false });
  },
  dismissOffer(): void {
    set({ offerDismissed: true });
  },
  /** Tests only. */
  reset(): void {
    set({
      active: false,
      part: "path",
      index: 0,
      screen: null,
      offerDismissed: false,
    });
  },
  get state(): TourState {
    return state;
  },
};

/**
 * A screen declares its part and stage. While the tour is on, it follows the
 * user: a new screen or stage moves it to that stage's first step.
 */
export function useTourScreen(part: TourPart, stage?: string): void {
  useEffect(() => {
    const previous = state.screen;
    set({ screen: { part, stage } });
    if (!state.active) return;
    if (previous?.part !== part || previous.stage !== stage) {
      const current = TOUR_STEPS[state.part][state.index];
      const sameStage =
        state.part === part && (!current?.stage || current.stage === stage);
      if (!sameStage) set({ part, index: firstStep(part, stage) });
    }
  }, [part, stage]);
}
