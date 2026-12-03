import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import type { Report } from "@/api/reviews";
import { t } from "@/copy/t";
import { summaryText } from "@/lib/summary";
import { ReportView, Waiting } from "@/screens/Report";

const report: Report = {
  id: "rv_1",
  prior_id: null,
  checked_at: "2026-07-02T03:00:00Z",
  status: "incomplete",
  coverage: "partial",
  source_mode: "cache",
  summary: {
    key: "summary.checked",
    counts: {
      checked: 2,
      confirmed: 1,
      refuted: 0,
      conflicting: 0,
      not_enough: 1,
      unchecked: 1,
      opinion_forecast: 1,
      signals: 1,
    },
  },
  checked_sources: [
    {
      url: "javascript:alert(1)",
      title: "<script>alert(1)</script>",
      authority: "exchange",
      read: true,
      read_via: "fetch",
    },
  ],
  limitations: [{ code: "search_failed", detail_key: "limit.search_failed" }],
  claims: [
    {
      id: "c1",
      text: "XDX chia cổ tức 12%",
      original_span: "chia cổ tức 12%",
      type: "fact",
      checked: true,
      verdict: "confirmed",
      explanation: null,
      explanation_key: "explain.confirmed",
      leak_note_key: "leak.confirmed_note",
      evidence: [
        {
          url: "https://hnx.vn/a",
          title: "Thông báo",
          authority: "exchange",
          date: "2026-07-01",
          date_kind: "published",
          retrieved_at: "2026-07-02T03:00:00Z",
          stance: "supports",
          sentence_ids: [2],
          excerpt: "Tỷ lệ 12%.",
          role: "decisive",
          note_key: "evidence.same_origin",
        },
      ],
    },
    {
      id: "c2",
      text: "Phí giữ chỗ",
      original_span: "phí giữ chỗ",
      type: "fact",
      checked: true,
      verdict: "not_enough_evidence",
      explanation: null,
      explanation_key: "explain.not_enough_evidence",
      leak_note_key: null,
      evidence: [],
    },
    {
      id: "c3",
      text: "Nhóm sẽ họp",
      original_span: "họp",
      type: "fact",
      checked: false,
      verdict: null,
      explanation: null,
      explanation_key: "claim.unchecked",
      leak_note_key: null,
      evidence: [],
    },
    {
      id: "c4",
      text: "Sẽ x2",
      original_span: "x2",
      type: "forecast",
      checked: false,
      verdict: null,
      explanation: null,
      explanation_key: "claim.no_verdict",
      leak_note_key: null,
      evidence: [],
    },
  ],
  persuasion_signals: [
    { type: "urgency", span: "vào ngay", explanation_key: "signal.urgency" },
  ],
  consequence_question: true,
};

const render = (r: Report) =>
  renderToStaticMarkup(
    createElement(ReportView, { report: r, onRecheck: () => {} }),
  );

test("report sections render from fixed copy and report data", () => {
  const html = render(report);
  const text = html.replace(/<[^>]+>/g, "");
  for (const key of [
    "check.scope",
    "check.incomplete",
    "coverage.partial",
    "limit.search_failed",
    "verdict.confirmed",
    "explain.confirmed",
    "leak.confirmed_note",
    "evidence.same_origin",
    "claim.uncertainty",
    "claim.unchecked",
    "claim.no_verdict",
    "signal.urgency",
    "signal.footer",
    "leak.consequence_question",
    "common.disclaimer",
  ]) {
    expect(text, key).toContain(t(key).replace(/"/g, "&quot;"));
  }
  expect(html).toContain("Kết quả đã lưu lúc 10:00 02/07/2026");
  // Zero-count parts are left out (F3).
  expect(text).toContain(summaryText(report.summary));
  expect(summaryText(report.summary)).not.toMatch(/\b0 /);
});

test("source titles render as text and unsafe links are not rendered", () => {
  const html = render(report);
  expect(html).toContain("&lt;script&gt;alert(1)&lt;/script&gt;");
  expect(html).not.toContain("<script>");
  expect(html).not.toContain("javascript:");
  expect(html).toContain('rel="noopener noreferrer"');
});

test("no Fact: summary.no_facts with opinions and signals still shown", () => {
  const html = render({
    ...report,
    status: "done",
    coverage: "complete",
    summary: { key: "summary.no_facts", counts: {} },
    claims: report.claims.filter((c) => c.type !== "fact"),
    consequence_question: false,
  });
  expect(html).toContain(t("summary.no_facts"));
  expect(html).toContain("Sẽ x2");
  expect(html).toContain(t("signal.urgency"));
  expect(html).not.toContain(t("check.incomplete"));
});

test("waiting marks stages only from the server stage", () => {
  const html = renderToStaticMarkup(
    createElement(Waiting, {
      stage: "reading",
      stillRunning: false,
      onReload: () => {},
    }),
  );
  const done = html.split(t("stage.state_done")).length - 1;
  const active = html.split(t("stage.state_active")).length - 1;
  expect([done, active]).toEqual([2, 1]);
  const none = renderToStaticMarkup(
    createElement(Waiting, {
      stage: null,
      stillRunning: false,
      onReload: () => {},
    }),
  );
  expect(none).not.toContain(t("stage.state_active"));
});
