/**
 * The report summary from fixed copy (F3 “Report”): the server sends a key
 * and counts; parts whose count is zero are left out here. Never LLM text.
 */
import { t } from "@/copy/t";

type Counts = Record<string, number>;

const VERDICTS = ["confirmed", "refuted", "conflicting", "not_enough"];
const EXTRAS = ["opinion_forecast", "signals"];

function list(parts: string[]): string {
  if (parts.length <= 1) return parts.join("");
  return (
    parts.slice(0, -1).join(t("summary.sep")) + t("summary.and") + parts.at(-1)
  );
}

export function summaryText(summary: { key: string; counts: Counts }): string {
  if (summary.key !== "summary.checked") return t(summary.key, summary.counts);
  const n = (name: string) => summary.counts[name] ?? 0;
  const sentences: string[] = [];

  const verdicts = VERDICTS.filter((v) => n(v) > 0).map((v) =>
    t(`summary.part_${v}`, { n: n(v) }),
  );
  if (n("checked") > 0)
    sentences.push(
      verdicts.length
        ? t("summary.checked_list", {
            checked: n("checked"),
            items: verdicts.join(t("summary.sep")),
          })
        : t("summary.checked_only", { checked: n("checked") }),
    );
  if (n("unchecked") > 0)
    sentences.push(t("summary.unchecked", { n: n("unchecked") }));

  const extras = EXTRAS.filter((e) => n(e) > 0).map((e) =>
    t(`summary.part_${e}`, { n: n(e) }),
  );
  if (extras.length) sentences.push(t("summary.has", { items: list(extras) }));

  return sentences.join(" ");
}
