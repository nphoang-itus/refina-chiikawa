import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, expect, test } from "vitest";
import { TourOffer } from "@/components/Tour";
import { hasKey, t } from "@/copy/t";
import {
  TOUR_STEPS,
  firstStep,
  stageSteps,
  tour,
  type TourPart,
} from "@/state/tour";

afterEach(() => tour.reset());

test("every tour step has a title and body in the copy file", () => {
  for (const part of Object.keys(TOUR_STEPS) as TourPart[]) {
    for (const step of TOUR_STEPS[part]) {
      expect(hasKey(`tour.${part}.${step.id}.title`), step.id).toBe(true);
      expect(hasKey(`tour.${part}.${step.id}.body`), step.id).toBe(true);
    }
  }
  for (let n = 1; n <= 7; n++) expect(hasKey(`tour.diagram.${n}`)).toBe(true);
});

test("the event part covers every stage, the process diagram included", () => {
  const stages = new Set(TOUR_STEPS.event.map((s) => s.stage));
  expect(stages).toEqual(
    new Set(["read", "order", "sell", "result", "reflect"]),
  );
  expect(TOUR_STEPS.event.some((s) => s.diagram)).toBe(true);
});

test("the tour opens at the first step of the current stage", () => {
  expect(firstStep("path")).toBe(0);
  const order = firstStep("event", "order");
  expect(TOUR_STEPS.event[order].id).toBe("budget");
  expect(
    stageSteps("event", "sell").map((i) => TOUR_STEPS.event[i].id),
  ).toEqual(["fill", "sell"]);

  tour.start("event", "result");
  expect(tour.state).toMatchObject({ active: true, part: "event" });
  expect(TOUR_STEPS.event[tour.state.index].id).toBe("result");
  tour.close();
  expect(tour.state.active).toBe(false);
});

test("the offer shows until dismissed or started, in memory only", () => {
  const html = () => renderToStaticMarkup(createElement(TourOffer));
  expect(html()).toContain(t("tour.offer.title"));
  tour.dismissOffer();
  expect(html()).toBe("");
  tour.reset();
  tour.start("path");
  expect(html()).toBe("");
});
