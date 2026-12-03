import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { Screen } from "@/App";
import { t } from "@/copy/t";
import { parseHash } from "@/lib/router";

test("home shows both actions, the virtual money line, reset and disclaimer", () => {
  const html = renderToStaticMarkup(
    createElement(Screen, { route: { name: "home" } }),
  );
  for (const key of [
    "home.title",
    "home.practice",
    "home.check",
    "home.virtual",
    "session.reset",
    "common.disclaimer",
  ]) {
    expect(html).toContain(t(key));
  }
  // Equal prominence: both actions share one element style.
  const cards = [
    ...html.matchAll(
      /<a href="#\/(path|check)" data-home-action="true" class="([^"]+)"/g,
    ),
  ];
  expect(cards.map((c) => c[1])).toEqual(["path", "check"]);
  expect(cards[0][2]).toBe(cards[1][2]);
});

test("home has the guide and help sections, linked from the app bar", () => {
  const html = renderToStaticMarkup(
    createElement(Screen, { route: { name: "home", section: "help" } }),
  );
  for (const id of ["about", "guide", "solution", "help"]) {
    expect(html).toContain(`id="${id}"`);
  }
  expect(html).toContain('href="#/guide"');
  expect(html).toMatch(/<a href="#\/help" aria-current="page"/);
});

test("hash routes", () => {
  expect(parseHash("#/practice/scenario_a")).toEqual({
    name: "practice",
    id: "scenario_a",
  });
  expect(parseHash("#/practice")).toEqual({ name: "path" });
  expect(parseHash("#/path")).toEqual({ name: "path" });
  expect(parseHash("#/path?signin=failed")).toEqual({
    name: "path",
    signinFailed: true,
  });
  expect(parseHash("#/lessons/ls_1")).toEqual({ name: "lesson", id: "ls_1" });
  expect(parseHash("#/event/event_x")).toEqual({
    name: "event",
    id: "event_x",
  });
  expect(parseHash("#/check")).toEqual({ name: "check" });
  expect(parseHash("#/report/rv_abc")).toEqual({
    name: "report",
    id: "rv_abc",
  });
  expect(parseHash("#/guide")).toEqual({ name: "home", section: "guide" });
  expect(parseHash("#/help")).toEqual({ name: "home", section: "help" });
  expect(parseHash("#/nope")).toEqual({ name: "home" });
});

test("no browser storage is used", async () => {
  const { readFileSync, readdirSync, statSync } = await import("node:fs");
  const { join } = await import("node:path");
  const walk = (dir: string): string[] =>
    readdirSync(dir).flatMap((n) =>
      statSync(join(dir, n)).isDirectory()
        ? walk(join(dir, n))
        : [join(dir, n)],
    );
  const code = walk(new URL("../src", import.meta.url).pathname)
    .filter((f) => /\.tsx?$/.test(f))
    .map((f) => readFileSync(f, "utf8"))
    .join("\n");
  expect(code).not.toMatch(/localStorage|sessionStorage|indexedDB/);
});

test("fonts are imported with unicode-range (per-weight CSS)", async () => {
  const { readFileSync } = await import("node:fs");
  const css = readFileSync(
    new URL("../src/styles.css", import.meta.url),
    "utf8",
  );
  // Per-subset files have no unicode-range: stacked Vietnamese marks break.
  expect(css).not.toMatch(/@fontsource\/[^/]+\/(vietnamese|latin)-/);
  expect(css).toContain("@fontsource/bricolage-grotesque/800.css");
});
