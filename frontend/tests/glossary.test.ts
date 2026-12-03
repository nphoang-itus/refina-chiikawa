import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { Screen } from "@/App";
import {
  GlossaryButton,
  GlossaryProvider,
  GlossaryText,
} from "@/components/Glossary";
import { GLOSSARY, t } from "@/copy/t";
import { GLOSSARY_GROUPS, splitGlossaryTerms } from "@/lib/glossary";

test("every glossary term has title, body, match and belongs to a group", () => {
  const grouped = GLOSSARY_GROUPS.flatMap((g) => g.terms);
  const terms = Object.keys(GLOSSARY);
  expect(terms.length).toBeGreaterThanOrEqual(28);
  expect(new Set(grouped)).toEqual(new Set(terms));
  for (const group of GLOSSARY_GROUPS) {
    expect(t(group.key)).not.toBe(group.key);
  }
  for (const [id, entry] of Object.entries(GLOSSARY)) {
    expect(entry.title.length, id).toBeGreaterThan(0);
    expect(entry.body.length, id).toBeGreaterThan(0);
    expect(entry.match.length, id).toBeGreaterThan(0);
  }
});

test("splitGlossaryTerms matches first occurrence only and prefers longer phrases", () => {
  const segments = splitGlossaryTerms(
    "Mã cổ phiếu trên HOSE có cổ phiếu lô 100, thêm lô nữa.",
  );
  const matched = segments.filter((s) => s.type === "term");
  expect(matched).toEqual([
    { type: "term", id: "ticker", text: "Mã cổ phiếu" },
    { type: "term", id: "exchange", text: "HOSE" },
    { type: "term", id: "stock", text: "cổ phiếu" },
    { type: "term", id: "lot", text: "lô" },
  ]);
});

test("splitGlossaryTerms respects Vietnamese boundaries and acronym case", () => {
  const noMatch = splitGlossaryTerms("Đừng lo lắng hay sợ lỗ khi đọc lối này.");
  expect(noMatch.every((s) => s.type === "text")).toBe(true);

  const ac = splitGlossaryTerms(
    "Lệnh LO hoặc ATO khớp lệnh vào T+2 trên sàn UPCoM.",
  );
  expect(ac.filter((s) => s.type === "term").map((s) => s.id)).toEqual([
    "lo",
    "ato",
    "order_fill",
    "settlement",
    "exchange",
  ]);
});

test("GlossaryText builds safe button elements without HTML injection", () => {
  const html = renderToStaticMarkup(
    createElement(
      GlossaryProvider,
      null,
      createElement(GlossaryButton),
      createElement(GlossaryText, {
        text: "Giá trần <script>alert(1)</script> và giá trần hôm sau.",
      }),
    ),
  );
  expect(html).toContain(t("help.glossary"));
  expect(html).toContain("&lt;script&gt;alert(1)&lt;/script&gt;");
  expect(html).not.toContain("<script>");
  const buttons = html.match(/<button[^>]*>Giá trần<\/button>/g) ?? [];
  expect(buttons).toHaveLength(1);
});

test("check screen renders help.glossary button and glossary terms", () => {
  const html = renderToStaticMarkup(
    createElement(Screen, { route: { name: "check" } }),
  );
  expect(html).toContain(t("help.glossary"));
  expect(html).toMatch(/<button[^>]*>Báo chí<\/button>/);
});
