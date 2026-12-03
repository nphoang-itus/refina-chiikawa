import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type PointerEvent,
} from "react";
import {
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Compass,
  GripHorizontal,
  Route,
  X,
} from "lucide-react";
import { GlossaryText } from "@/components/Glossary";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { hasKey, t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { navigate } from "@/lib/router";
import {
  TOUR_STEPS,
  stageSteps,
  tour,
  useTour,
  type TourPart,
} from "@/state/tour";

const GAP = 12;
const EDGE = 16;
/** Space between the target and the edge of the lit area. */
const HOLE = 8;

interface Hole {
  top: number;
  left: number;
  width: number;
  height: number;
  radius: string;
}

/** The visible element for a `data-tour` value (context renders twice). */
function findTarget(id: string | undefined): HTMLElement | null {
  if (!id) return null;
  for (const el of document.querySelectorAll<HTMLElement>(
    `[data-tour="${id}"]`,
  )) {
    const box = el.getBoundingClientRect();
    if (box.width > 0 && box.height > 0) return el;
  }
  return null;
}

/** Room left above the phone sticky action bar, when one is on screen. */
function bottomLimit(): number {
  const bar = document.querySelector<HTMLElement>(".sticky-bar");
  if (bar && getComputedStyle(bar).position === "fixed") {
    const top = bar.getBoundingClientRect().top;
    if (top > 0) return top - 8;
  }
  return window.innerHeight - EDGE;
}

/** Ancestors with their own scroll bar, nearest first (the event sources). */
function scrollParents(el: HTMLElement): HTMLElement[] {
  const found: HTMLElement[] = [];
  for (
    let node = el.parentElement;
    node && node !== document.body;
    node = node.parentElement
  ) {
    const { overflowY } = getComputedStyle(node);
    if (
      /(auto|scroll)/.test(overflowY) &&
      node.scrollHeight > node.clientHeight
    )
      found.push(node);
  }
  return found;
}

/** The part of the target that is not cut off by a scrolling ancestor. */
function visibleBox(el: HTMLElement): DOMRect {
  let { top, bottom, left, right } = el.getBoundingClientRect();
  for (const parent of scrollParents(el)) {
    const clip = parent.getBoundingClientRect();
    top = Math.max(top, clip.top);
    bottom = Math.min(bottom, clip.bottom);
    left = Math.max(left, clip.left);
    right = Math.min(right, clip.right);
  }
  return new DOMRect(
    left,
    top,
    Math.max(0, right - left),
    Math.max(0, bottom - top),
  );
}

/** Keep a dragged card fully on screen. */
function clamp(
  place: { top: number; left: number },
  width: number,
  height: number,
): { top: number; left: number } {
  return {
    top: Math.min(
      Math.max(place.top, EDGE),
      window.innerHeight - height - EDGE,
    ),
    left: Math.min(
      Math.max(place.left, EDGE),
      window.innerWidth - width - EDGE,
    ),
  };
}

/**
 * The top of the free area: below the app bar and, on the event screen, below
 * the sticky step bar, unless that bar is what the step explains.
 */
function topLimit(target?: HTMLElement | null): number {
  let bottom =
    document.querySelector("header")?.getBoundingClientRect().bottom ?? 0;
  const stepper = document.querySelector<HTMLElement>(
    '[data-tour="event-stepper"]',
  );
  if (
    stepper &&
    stepper !== target &&
    getComputedStyle(stepper).position === "sticky"
  ) {
    const box = stepper.getBoundingClientRect();
    if (box.top < bottom + 40) bottom = Math.max(bottom, box.bottom);
  }
  return bottom + 8;
}

/** The app bar only: the dim layer always covers it. */
function barBottom(): number {
  return document.querySelector("header")?.getBoundingClientRect().bottom ?? 0;
}

/** The order process from decision to result (F1), drawn with elements. */
export function OrderProcess() {
  const steps = [1, 2, 3, 4, 5, 6, 7];
  return (
    <ol
      aria-label={t("tour.diagram_label")}
      className="mt-3 flex flex-wrap items-center gap-x-1 gap-y-2"
    >
      {steps.map((n) => (
        <li key={n} className="flex items-center gap-1">
          <span className="rounded-full bg-accent-soft px-2.5 py-1 text-sm font-medium text-accent-strong">
            {t(`tour.diagram.${n}`)}
          </span>
          {n < steps.length && (
            <ArrowRight
              aria-hidden
              className="size-4 shrink-0 text-muted-foreground"
            />
          )}
        </li>
      ))}
    </ol>
  );
}

/**
 * The step card of the guided tour for one screen. It sits next to the part
 * it explains, outlines that part, never disables a control and closes at any
 * step (F1 Walkthrough).
 */
export function TourCoach({
  part,
  stage,
  startEvent,
  skip,
}: {
  part: TourPart;
  stage?: string;
  /** Step ids that do not apply to this screen (a watch-only lesson). */
  skip?: readonly string[];
  /** Path part: the event the last step opens. */
  startEvent?: { id: string; title: string } | null;
}) {
  const state = useTour();
  const card = useRef<HTMLDivElement>(null);
  const [place, setPlace] = useState<{ top: number; left: number } | null>(
    null,
  );
  // The lit area around the target; the rest of the screen is dimmed.
  const [hole, setHole] = useState<Hole | null>(null);
  // Where the user dragged the card to, kept until the step changes.
  const manual = useRef<{ top: number; left: number } | null>(null);
  // Folded to one line, so the user can reach what the card covers.
  const [mini, setMini] = useState(false);
  const covering = useRef(false);
  const drag = useRef<{
    x: number;
    y: number;
    top: number;
    left: number;
  } | null>(null);
  // Optional targets on screen, for the screen and stage they were read on.
  const [seen, setSeen] = useState<{ key: string; ids: Set<string> }>({
    key: "",
    ids: new Set(),
  });
  const stageKey = `${part}:${stage ?? ""}`;
  const present = seen.key === stageKey ? seen.ids : new Set<string>();

  const on = state.active && state.part === part;
  const steps = TOUR_STEPS[part];
  const allInStage = stageSteps(part, stage);
  // Optional steps are left out while their target is not on screen.
  const inStage = allInStage.filter((index) => {
    const step = steps[index];
    if (skip?.includes(step.id)) return false;
    return !step.optional || (step.target && present.has(step.target));
  });
  const step = on ? steps[state.index] : undefined;
  const position = inStage.indexOf(state.index);

  // Which optional targets are on screen (re-checked as the page changes).
  useEffect(() => {
    if (!on) return;
    const check = () => {
      const found = new Set<string>();
      for (const index of allInStage) {
        const target = steps[index].target;
        if (target && findTarget(target)) found.add(target);
      }
      setSeen((old) =>
        old.key === stageKey &&
        old.ids.size === found.size &&
        [...found].every((id) => old.ids.has(id))
          ? old
          : { key: stageKey, ids: found },
      );
    };
    check();
    const observer = new MutationObserver(check);
    observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, [on, stage, part]);

  // An optional step whose target left the screen moves to the next one.
  useEffect(() => {
    if (!on || !step || position !== -1 || seen.key !== stageKey) return;
    const next = inStage.find((index) => index > state.index);
    if (next !== undefined) tour.go(next);
  });

  // Outline the target, bring it into view and place the card next to it.
  useLayoutEffect(() => {
    if (!step) return;
    const target = findTarget(step.target);
    target?.setAttribute("data-tour-active", "");
    manual.current = null;
    setMini(false);
    const smooth = !window.matchMedia("(prefers-reduced-motion: reduce)")
      .matches;
    // Scroll once so the target and the card fit together, the card below
    // the target; a target too tall for that starts at the top instead.
    const scroll = requestAnimationFrame(() => {
      const el = card.current;
      if (!target || !el) return;
      // First inside any column with its own scroll bar, then the page.
      for (const parent of scrollParents(target)) {
        const clip = parent.getBoundingClientRect();
        const own = target.getBoundingClientRect();
        if (own.top < clip.top || own.bottom > clip.bottom)
          parent.scrollTop += own.top - clip.top - HOLE;
      }
      const box = visibleBox(target);
      const high = topLimit(target);
      const room = bottomLimit() - high;
      const need = box.height + GAP + el.offsetHeight;
      const top = need <= room ? high + (room - need) / 2 : high;
      window.scrollBy({
        top: box.top - top,
        behavior: smooth ? "smooth" : "auto",
      });
    });

    let frame = 0;
    const layout = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const el = card.current;
        if (!el) return;
        const height = el.offsetHeight;
        const width = el.offsetWidth;
        const low = bottomLimit();
        const high = topLimit(target);
        const centre = Math.max(EDGE, (window.innerWidth - width) / 2);
        const box = target ? visibleBox(target) : undefined;
        // The lit area stops at the app bar, which stays dimmed.
        const bar = barBottom();
        const holeTop = box ? Math.max(box.top - HOLE, bar) : 0;
        setHole(
          box
            ? {
                top: holeTop,
                left: box.left - HOLE,
                width: box.width + HOLE * 2,
                height: Math.max(0, box.bottom + HOLE - holeTop),
                radius: "1.25rem",
              }
            : null,
        );
        const put = (spot: { top: number; left: number }) => {
          covering.current =
            !!box &&
            spot.top < box.bottom &&
            spot.top + height > box.top &&
            spot.left < box.right &&
            spot.left + width > box.left;
          setPlace(spot);
        };
        if (manual.current) {
          put(clamp(manual.current, width, height));
          return;
        }
        if (!box) {
          put({ top: Math.max(high, low - height), left: centre });
          return;
        }
        // Below, above, right, then left of the target; overlap only when
        // none of them has room (a tall part on a phone).
        const across = Math.min(
          Math.max(box.left, EDGE),
          window.innerWidth - width - EDGE,
        );
        const beside = Math.min(Math.max(box.top, high), low - height);
        if (box.bottom + GAP + height <= low)
          put({ top: box.bottom + GAP, left: across });
        else if (box.top - GAP - height >= high)
          put({ top: box.top - GAP - height, left: across });
        else if (box.right + GAP + width <= window.innerWidth - EDGE)
          put({ top: beside, left: box.right + GAP });
        else if (box.left - GAP - width >= EDGE)
          put({ top: beside, left: box.left - GAP - width });
        else put({ top: Math.max(high, low - height), left: across });
      });
    };
    layout();
    // Capture: also hears scrolling inside a column with its own scroll bar.
    document.addEventListener("scroll", layout, {
      capture: true,
      passive: true,
    });
    window.addEventListener("resize", layout);
    const resize = new ResizeObserver(layout);
    if (target) resize.observe(target);
    if (card.current) resize.observe(card.current);
    return () => {
      cancelAnimationFrame(scroll);
      cancelAnimationFrame(frame);
      document.removeEventListener("scroll", layout, { capture: true });
      window.removeEventListener("resize", layout);
      resize.disconnect();
      target?.removeAttribute("data-tour-active");
    };
  }, [step, seen]);

  // Room at the end of the page, so every part can scroll above the card.
  useEffect(() => {
    if (!on || !card.current) return;
    const el = card.current;
    const pad = () => {
      document.body.style.paddingBottom = `${el.offsetHeight + 24}px`;
    };
    pad();
    const resize = new ResizeObserver(pad);
    resize.observe(el);
    return () => {
      resize.disconnect();
      document.body.style.paddingBottom = "";
    };
  }, [on, step]);

  // Touching the page while the card covers the part it explains folds it.
  useEffect(() => {
    if (!on) return;
    const onDown = (event: globalThis.PointerEvent) => {
      if (covering.current && !card.current?.contains(event.target as Node))
        setMini(true);
    };
    document.addEventListener("pointerdown", onDown, true);
    return () => document.removeEventListener("pointerdown", onDown, true);
  }, [on]);

  // Escape closes the tour, unless a sheet or dialog is open on top.
  useEffect(() => {
    if (!on) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      if (document.querySelector("dialog[open]")) return;
      tour.close();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [on]);

  if (!step || position === -1) return null;

  // A fixed count: skipped optional steps simply jump ahead.
  const total = steps.length;
  const number = state.index + 1;
  const prev = inStage[position - 1];
  const next = inStage[position + 1];
  const key = `tour.${part}.${step.id}`;
  const last = part === "path" && step.id === "start";
  const done = part === "lesson" && step.id === "done";

  const onGrab = (event: PointerEvent<HTMLDivElement>) => {
    if ((event.target as HTMLElement).closest("button") || !place) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { x: event.clientX, y: event.clientY, ...place };
  };
  const onMove = (event: PointerEvent<HTMLDivElement>) => {
    const start = drag.current;
    const el = card.current;
    if (!start || !el) return;
    const next = clamp(
      {
        top: start.top + event.clientY - start.y,
        left: start.left + event.clientX - start.x,
      },
      el.offsetWidth,
      el.offsetHeight,
    );
    manual.current = next;
    setPlace(next);
  };
  const onDrop = () => {
    drag.current = null;
  };

  return (
    <>
      {/* Dims everything but the part being explained; clicks pass through. */}
      <div
        aria-hidden
        data-tour-dim=""
        style={
          hole
            ? {
                top: hole.top,
                left: hole.left,
                width: hole.width,
                height: hole.height,
                borderRadius: hole.radius,
              }
            : { inset: 0 }
        }
        className={cn(
          "pointer-events-none fixed z-40 motion-safe:transition-[top,left,width,height] motion-safe:duration-200",
          hole
            ? "shadow-[0_0_0_200vmax_var(--tour-dim)]"
            : "bg-[var(--tour-dim)]",
        )}
      />
      <div
        ref={card}
        role="region"
        aria-label={t("tour.label")}
        aria-live="polite"
        style={{
          top: place?.top ?? -9999,
          left: place?.left ?? 0,
          visibility: place ? "visible" : "hidden",
        }}
        className="fixed z-50 w-[min(24rem,calc(100vw-2rem))] rounded-card border border-accent/40 bg-surface p-4 shadow-card"
      >
        {/* Hold and drag this row to move the card. */}
        <div
          title={t("tour.drag")}
          onPointerDown={onGrab}
          onPointerMove={onMove}
          onPointerUp={onDrop}
          onPointerCancel={onDrop}
          className="-mx-4 -mt-4 flex cursor-grab touch-none items-center justify-between gap-2 rounded-t-card px-4 pt-2 select-none active:cursor-grabbing"
        >
          <p className="flex items-center gap-1.5 text-sm font-medium text-accent-strong">
            <GripHorizontal
              aria-hidden
              className="size-4 text-muted-foreground"
            />
            <Compass aria-hidden className="size-4" />
            {t("tour.label")} · {t("tour.step", { n: number, total })}
          </p>
          <span className="flex items-center">
            <button
              type="button"
              onClick={() => setMini((m) => !m)}
              aria-expanded={!mini}
              aria-label={t(mini ? "tour.expand" : "tour.fold")}
              className="grid size-11 shrink-0 place-items-center rounded-full text-muted-foreground hover:bg-sunken"
            >
              {mini ? (
                <ChevronUp aria-hidden className="size-5" />
              ) : (
                <ChevronDown aria-hidden className="size-5" />
              )}
            </button>
            <button
              type="button"
              onClick={tour.close}
              aria-label={t("tour.close")}
              className="-mr-2 grid size-11 shrink-0 place-items-center rounded-full text-muted-foreground hover:bg-sunken"
            >
              <X aria-hidden className="size-5" />
            </button>
          </span>
        </div>
        {mini ? (
          <button
            type="button"
            onClick={() => setMini(false)}
            className="flex min-h-11 w-full items-center text-left font-semibold"
          >
            {t(`${key}.title`)}
          </button>
        ) : (
          <>
            {/* On phones the text scrolls inside the card, so the card stays
            small and the buttons stay in view. */}
            <div
              tabIndex={0}
              className="-mx-1 max-h-[26dvh] overflow-y-auto px-1 focus-visible:outline-2 focus-visible:outline-ring sm:max-h-[60dvh]"
            >
              <p className="font-semibold">{t(`${key}.title`)}</p>
              <p className="mt-1">
                <GlossaryText
                  text={t(`${key}.body`, { title: startEvent?.title ?? "" })}
                />
              </p>
              {hasKey(`${key}.how`) && (
                <p className="mt-3 rounded-control bg-sunken px-3 py-2">
                  <span className="block text-sm font-semibold text-accent-strong">
                    {t("tour.how")}
                  </span>
                  <GlossaryText text={t(`${key}.how`)} />
                </p>
              )}
              {step.diagram && <OrderProcess />}
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-2">
              {prev !== undefined && (
                <Button variant="outline" onClick={() => tour.go(prev)}>
                  {t("tour.prev")}
                </Button>
              )}
              {next !== undefined && (
                <Button onClick={() => tour.go(next)}>
                  {t("tour.next")}
                  <ArrowRight aria-hidden />
                </Button>
              )}
              {last && startEvent && (
                <Button
                  onClick={() => {
                    tour.start("event", "read");
                    navigate({ name: "event", id: startEvent.id });
                  }}
                >
                  {t("tour.path.start_button")}
                  <ArrowRight aria-hidden />
                </Button>
              )}
              {done && (
                <Button
                  onClick={() => {
                    tour.close();
                    navigate({ name: "path" });
                  }}
                >
                  {t("tour.lesson.done_button")}
                </Button>
              )}
            </div>
            {next === undefined && !last && !done && (
              <p className="mt-3 text-muted-foreground">
                {t("tour.do_action")}
              </p>
            )}
          </>
        )}
      </div>
    </>
  );
}

/** “Xem hướng dẫn”: reopens the tour at the current screen and stage. */
export function TourButton() {
  return (
    <Button variant="outline" onClick={tour.reopen}>
      <Route aria-hidden />
      {t("tour.open")}
    </Button>
  );
}

/** Offered on the path while nothing is finished; dismissed for the page session. */
export function TourOffer() {
  const state = useTour();
  if (state.active || state.offerDismissed) return null;
  return (
    <Card className="mb-6 border-accent/40 bg-accent-soft/50">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <Compass aria-hidden className="size-5" />
        {t("tour.offer.title")}
      </h2>
      <p className="mt-2">{t("tour.offer.body")}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button onClick={() => tour.start("path")}>
          {t("tour.offer.start")}
          <ArrowRight aria-hidden />
        </Button>
        <Button variant="outline" onClick={tour.dismissOffer}>
          {t("tour.offer.later")}
        </Button>
      </div>
    </Card>
  );
}
