import { describe, expect, it } from "vitest";
import { eventChoices, isWatch, openingLevel } from "@/lib/eventForm";

const real = { fictional: false, form: null };

describe("fictional event forms (F10, P7.28)", () => {
  it("opens a fictional lesson at its form, whatever the user's level", () => {
    expect(openingLevel({ fictional: true, form: "limit" }, "simple")).toBe(
      "limit",
    );
    expect(openingLevel({ fictional: true, form: "simple" }, "full")).toBe(
      "simple",
    );
  });

  it("opens a real event, or a watch lesson, at the user's level", () => {
    expect(openingLevel(real, "full")).toBe("full");
    expect(openingLevel({ fictional: true, form: "watch" }, "limit")).toBe(
      "limit",
    );
  });

  it("offers no buy in a watch-only lesson", () => {
    const watch = { fictional: true, form: "watch" } as const;
    expect(isWatch(watch)).toBe(true);
    expect(eventChoices(watch)).toEqual(["wait", "decline"]);
    expect(eventChoices(real)).toEqual(["wait", "decline", "buy"]);
    expect(isWatch({ fictional: false, form: "watch" })).toBe(false);
  });
});
