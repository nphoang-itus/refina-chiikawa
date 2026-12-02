import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { App } from "@/App";
import copy from "@/copy/vi.json";

test("renders the app title from Vietnamese copy", () => {
  expect(renderToStaticMarkup(createElement(App))).toContain(copy.home.title);
});
