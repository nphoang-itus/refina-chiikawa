import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "vitest";
import { COPY_KEYS, GLOSSARY, t } from "@/copy/t";
import { summaryText } from "@/lib/summary";

const SRC = new URL("../src", import.meta.url).pathname;

function sources(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return sources(path);
    return /\.tsx?$/.test(name) && !name.endsWith(".d.ts") ? [path] : [];
  });
}

const each = (prefix: string, names: string[]) =>
  names.map((n) => `${prefix}${n}`);
const VERDICTS = ["confirmed", "refuted", "conflicting", "not_enough_evidence"];
const SIGNALS = [
  "exclusivity",
  "secrecy",
  "urgency",
  "guarantee",
  "claimed_authority",
  "payment_request",
];
const LIMITS = [
  "cap_reached",
  "claims_truncated",
  "claim_dropped",
  "search_failed",
  "no_relevant_result",
  "source_unreadable",
  "source_truncated",
  "fetch_blocked",
  "evidence_failed",
  "budget_reached",
  "timeout",
];

/** Keys built at run time in the screens, or sent by the server (F3 contract). */
const DYNAMIC = [
  ...each("practice.choice_", ["wait", "decline", "allocate"]),
  ...each("practice.allocation_", ["25", "100"]),
  ...each("practice.", ["favourable", "adverse"]),
  ...each("check.", [
    "too_short",
    "too_long",
    "url_only",
    "out_of_scope_language",
    "interrupted",
    "busy",
  ]),
  ...each("stage.", ["analysing", "searching", "reading", "preparing"]),
  ...each("stage.state_", ["done", "active", "waiting"]),
  ...each("source.", ["live", "cache", "sample", "curated"]),
  ...each("status.", ["done", "incomplete"]),
  ...each("coverage.", ["complete", "partial", "unavailable"]),
  ...each("limit.", LIMITS),
  ...each("verdict.", VERDICTS),
  ...each("explain.", VERDICTS),
  ...each("evidence.", [
    "decisive",
    "context",
    "same_origin",
    "superseded",
    "press_context",
    "out_of_scope_entity",
    "date_unknown",
    "time_mismatch",
  ]),
  ...each("stance.", ["supports", "refutes"]),
  ...each("authority.", [
    "regulator",
    "exchange",
    "depository",
    "issuer",
    "press",
  ]),
  ...each("signal.label_", SIGNALS),
  ...each("signal.", SIGNALS),
  ...each("leak.", ["unresolved", "confirmed_note", "consequence_question"]),
  ...each("claim.", ["unchecked", "no_verdict"]),
  ...each("summary.", ["checked", "no_facts"]),
  ...each("path.stage_1_", ["title", "goal"]),
  ...each("path.stage_2_", ["title", "goal"]),
  ...each("path.stage_3_", ["title", "goal"]),
  ...Object.keys(GLOSSARY).flatMap((term) => [
    `glossary.${term}.title`,
    `glossary.${term}.body`,
  ]),
  "help.glossary",
  "help.glossary_prices",
  "help.glossary_orders",
  "help.glossary_fees",
  "help.glossary_sources",
  "session.no_session",
  "session.cookies_blocked",
  ...each("error.", [
    "bad_request",
    "consent_required",
    "idempotency_conflict",
    "idempotency_key_required",
    "internal_error",
    "interrupted",
    "invalid_allocation",
    "invalid_budget",
    "invalid_choice",
    "invalid_reason",
    "invalid_request",
    "ip_quota",
    "not_found",
    "origin_rejected",
    "pending",
    "reflection_quota",
    "request_failed",
    "review_running",
    "session_quota",
    "text_mismatch",
    "too_long",
    "too_short",
    "unknown_scenario",
    "url_only",
    "network",
  ]),
];

test("every literal key used in the code exists in vi.json", () => {
  const used = new Set<string>();
  for (const file of sources(SRC)) {
    for (const match of readFileSync(file, "utf8").matchAll(
      /\bt\(\s*"([^"]+)"/g,
    )) {
      used.add(match[1]);
    }
  }
  expect(used.size).toBeGreaterThan(50);
  expect([...used].filter((key) => !COPY_KEYS.has(key))).toEqual([]);
});

test("every dynamic and server-sent key exists in vi.json", () => {
  expect(DYNAMIC.filter((key) => !COPY_KEYS.has(key))).toEqual([]);
});

test("summary placeholders are all filled from counts", () => {
  const text = t("summary.checked", {
    checked: 2,
    confirmed: 1,
    refuted: 0,
    conflicting: 0,
    not_enough: 1,
    unchecked: 1,
    opinion_forecast: 2,
    signals: 3,
  });
  expect(text).not.toMatch(/\{\w+\}/);
});

test("summary leaves out zero-count parts", () => {
  const counts = {
    checked: 2,
    confirmed: 0,
    refuted: 1,
    conflicting: 1,
    not_enough: 0,
    unchecked: 0,
    opinion_forecast: 1,
    signals: 1,
  };
  expect(summaryText({ key: "summary.checked", counts })).toBe(
    "Đã kiểm tra 2 dữ kiện: 1 bị bác bỏ, 1 có nguồn mâu thuẫn. " +
      "Có 1 ý kiến hoặc dự đoán và 1 dấu hiệu thúc giục.",
  );
  expect(
    summaryText({
      key: "summary.checked",
      counts: {
        ...counts,
        refuted: 0,
        conflicting: 0,
        opinion_forecast: 0,
        signals: 0,
        unchecked: 1,
      },
    }),
  ).toBe("Đã kiểm tra 2 dữ kiện. Chưa kiểm tra 1 dữ kiện.");
  expect(summaryText({ key: "summary.no_facts", counts: {} })).toBe(
    t("summary.no_facts"),
  );
});

test("copy carries no brand name and no advice wording", () => {
  const all = [...COPY_KEYS]
    .map((key) => t(key))
    .join("\n")
    .toLowerCase();
  expect(all).not.toContain("momo");
  for (const phrase of ["nên mua", "nên bán", "an toàn để", "giá mục tiêu"]) {
    expect(all).not.toContain(phrase);
  }
});
