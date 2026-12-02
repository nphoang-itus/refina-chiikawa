import type { Evidence, Verdict } from "@/api/reviews";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatDate, formatVietnamTime } from "@/lib/format";

const BADGE: Record<Verdict, string> = {
  confirmed: "border-verdict-confirmed text-verdict-confirmed",
  refuted: "border-verdict-refuted text-verdict-refuted border-dashed",
  conflicting:
    "border-verdict-conflicting text-verdict-conflicting border-double border-4",
  not_enough_evidence:
    "border-verdict-unknown text-verdict-unknown border-dotted",
};

/** Fixed label; shape and colour together, never a whole-card colour (F3). */
export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border-2 bg-background px-3 py-0.5 text-sm font-semibold",
        BADGE[verdict],
      )}
    >
      {t(`verdict.${verdict}`)}
    </span>
  );
}

/** Only https links are rendered (sources are allowlisted https pages). */
export function safeUrl(url: string): boolean {
  try {
    return new URL(url).protocol === "https:";
  } catch {
    return false;
  }
}

function sourceDate(item: Evidence): string {
  if (!item.date || item.date_kind === "unknown") return t("date.unknown");
  return t(
    item.date_kind === "event" ? "evidence.event" : "evidence.published",
    {
      date: formatDate(item.date),
    },
  );
}

export function EvidenceList({ items }: { items: Evidence[] }) {
  if (items.length === 0) {
    return (
      <p className="mt-2 text-sm text-muted-foreground">
        {t("claim.no_evidence")}
      </p>
    );
  }
  return (
    <details className="mt-3">
      <summary className="flex min-h-11 cursor-pointer items-center font-medium">
        {t("claim.evidence_toggle", { n: items.length })}
      </summary>
      <ul className="mt-2 space-y-3">
        {items.map((item, index) => (
          <li key={index} className="rounded-md border border-border p-3">
            <p className="text-sm text-muted-foreground">
              {t(`evidence.${item.role}`)} · {t(`authority.${item.authority}`)}{" "}
              · {t(`stance.${item.stance}`)}
            </p>
            <p className="font-semibold">{item.title}</p>
            <blockquote className="my-2 border-l-4 border-border pl-3 italic">
              {t("common.quote", { text: item.excerpt })}
            </blockquote>
            {item.note_key && <p className="text-sm">{t(item.note_key)}</p>}
            <p className="text-sm text-muted-foreground">
              {sourceDate(item)} ·{" "}
              {t("evidence.retrieved", {
                time: formatVietnamTime(item.retrieved_at),
              })}
            </p>
            {safeUrl(item.url) && (
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-11 items-center underline underline-offset-4"
              >
                {t("evidence.open_source")}
              </a>
            )}
          </li>
        ))}
      </ul>
    </details>
  );
}
