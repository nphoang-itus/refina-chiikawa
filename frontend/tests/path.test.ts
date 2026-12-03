import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import type { PathResponse } from "@/api/client";
import { GlossaryProvider } from "@/components/Glossary";
import { t } from "@/copy/t";
import { groupLessonsByStage, PathView } from "@/screens/Path";

const pathFixture: PathResponse = {
  order_level: "simple",
  habits: [],
  generated: [],
  practice_next: null,
  lessons: [
    {
      id: "scenario_a",
      kind: "scenario",
      stage: 1,
      order: 1,
      title: "Lời mời nhóm kín",
      topic_id: "topic_exclusive_tip",
      state: "done",
    },
    {
      id: "scenario_b",
      kind: "scenario",
      stage: 1,
      order: 2,
      title: "Sự kiện thật và dự đoán giá",
      topic_id: "topic_event_vs_price",
      state: "done",
    },
    {
      id: "scenario_c",
      kind: "scenario",
      stage: 1,
      order: 3,
      title: "Nguồn gốc thông tin",
      topic_id: "topic_source_origin",
      state: "done",
    },
    {
      id: "event_lesson_d",
      kind: "event",
      stage: 2,
      order: 4,
      title: "Đọc bảng giá cơ bản",
      topic_id: "topic_reading_prices",
      state: "new",
    },
    {
      id: "event_lesson_e",
      kind: "event",
      stage: 2,
      order: 5,
      title: "Lô và bước giá",
      topic_id: "topic_lot_and_tick",
      state: "new",
    },
    {
      id: "event_lesson_g",
      kind: "event",
      stage: 3,
      order: 6,
      title: "Phí, thuế và T+2",
      topic_id: "topic_fees_tax_settlement",
      state: "new",
    },
  ],
  events: [],
  topics: [
    {
      id: "topic_exclusive_tip",
      title: "Tin độc quyền",
      mastery: "understood",
    },
    {
      id: "topic_event_vs_price",
      title: "Sự kiện và giá",
      mastery: "understood",
    },
    { id: "topic_source_origin", title: "Nguồn gốc", mastery: "understood" },
    { id: "topic_reading_prices", title: "Đọc giá", mastery: "new" },
    { id: "topic_lot_and_tick", title: "Lô và bước giá", mastery: "new" },
    { id: "topic_fees_tax_settlement", title: "Phí và thuế", mastery: "new" },
  ],
  suggestion: { kind: "lesson", id: "event_lesson_d" },
};

test("groupLessonsByStage keeps scenarios and fictional events in order within each stage", () => {
  const reversed = [...pathFixture.lessons].reverse();
  const grouped = groupLessonsByStage(reversed);
  expect(grouped.map((g) => g.stage)).toEqual([1, 2, 3]);
  expect(grouped[0].lessons.map((l) => [l.id, l.order, l.kind])).toEqual([
    ["scenario_a", 1, "scenario"],
    ["scenario_b", 2, "scenario"],
    ["scenario_c", 3, "scenario"],
  ]);
  expect(grouped[1].lessons.map((l) => [l.id, l.order, l.kind])).toEqual([
    ["event_lesson_d", 4, "event"],
    ["event_lesson_e", 5, "event"],
  ]);
  expect(grouped[2].lessons.map((l) => [l.id, l.order, l.kind])).toEqual([
    ["event_lesson_g", 6, "event"],
  ]);
});

test("PathView renders stages with title and goal and links scenarios and fictional events", () => {
  const html = renderToStaticMarkup(
    createElement(
      GlossaryProvider,
      null,
      createElement(PathView, { path: pathFixture, saved: [] }),
    ),
  );
  const text = html.replace(/<[^>]+>/g, "");
  for (const stage of [1, 2, 3]) {
    expect(text).toContain(t(`path.stage_${stage}_title`));
    expect(text).toContain(t(`path.stage_${stage}_goal`));
  }
  expect(html).toMatch(/<button[^>]*>nguồn gốc<\/button>/);
  expect(html).toMatch(/<button[^>]*>báo chí<\/button>/);
  expect(html.indexOf(t("path.stage_1_title"))).toBeLessThan(
    html.indexOf(t("path.stage_2_title")),
  );
  expect(html.indexOf(t("path.stage_2_title"))).toBeLessThan(
    html.indexOf(t("path.stage_3_title")),
  );
  expect(html).toContain('href="#/practice/scenario_a"');
  expect(html).toContain('href="#/event/event_lesson_d"');
  expect(html).toContain('<ol start="1"');
  expect(html).toContain('<ol start="4"');
  expect(html).toContain('<ol start="6"');
  expect(html).toContain(t("path.state_done"));
  expect(html).toContain(t("path.state_new"));
});
