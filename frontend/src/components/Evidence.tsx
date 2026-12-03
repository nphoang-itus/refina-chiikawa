import {
  ArrowLeftRight,
  ChevronDown,
  CircleCheck,
  CircleDashed,
  CircleX,
  ExternalLink,
  type LucideIcon,
} from "lucide-react";
import type { Evidence, Verdict } from "@/api/reviews";
import { GlossaryText } from "@/components/Glossary";
import { Badge } from "@/components/ui/badge";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatDate, formatVietnamTime } from "@/lib/format";

const BADGE: Record<Verdict, { icon: LucideIcon; className: string }> = {
  confirmed: {
    icon: CircleCheck,
    className: "bg-verdict-confirmed-soft text-verdict-confirmed",
  },
  refuted: {
    icon: CircleX,
    className: "bg-verdict-refuted-soft text-verdict-refuted",
  },
  conflicting: {
    icon: ArrowLeftRight,
    className: "bg-verdict-conflicting-soft text-verdict-conflicting",
  },
  not_enough_evidence: {
    icon: CircleDashed,
    className: "bg-verdict-unknown-soft text-verdict-unknown",
  },
};

/** Fixed label + distinct icon + colour; colour stays on the badge only (F3). */
export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const { icon: Icon, className } = BADGE[verdict];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-semibold",
        className,
      )}
    >
      <Icon aria-hidden className="size-4 shrink-0" strokeWidth={2.25} />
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

/** “Mở nguồn” link: new tab, no opener, https only. */
export function SourceLink({ url }: { url: string }) {
  if (!safeUrl(url)) return null;
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex min-h-11 items-center gap-1.5 font-medium text-accent underline-offset-4 hover:underline"
    >
      {t("evidence.open_source")}
      <ExternalLink aria-hidden className="size-4" />
    </a>
  );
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
      <p className="mt-3 text-sm text-muted-foreground">
        {t("claim.no_evidence")}
      </p>
    );
  }
  return (
    <details className="group mt-3 border-t border-border pt-1">
      <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-2 font-medium text-accent [&::-webkit-details-marker]:hidden">
        {t("claim.evidence_toggle", { n: items.length })}
        <ChevronDown
          aria-hidden
          className="size-5 motion-safe:transition-transform group-open:rotate-180"
        />
      </summary>
      <ul className="mt-2 space-y-3">
        {items.map((item, index) => (
          <li key={index} className="rounded-control bg-sunken p-3 sm:p-4">
            <div className="flex flex-wrap gap-1.5">
              <Badge tone={item.role === "decisive" ? "accent" : "neutral"}>
                {t(`evidence.${item.role}`)}
              </Badge>
              <Badge>{t(`authority.${item.authority}`)}</Badge>
              <Badge>{t(`stance.${item.stance}`)}</Badge>
            </div>
            <p className="mt-2 font-semibold">
              <GlossaryText text={item.title} />
            </p>
            <blockquote className="my-3 border-l-4 border-accent/40 bg-surface py-2 pr-3 pl-3 italic">
              <GlossaryText text={t("common.quote", { text: item.excerpt })} />
            </blockquote>
            {item.note_key && (
              <p className="text-sm">
                <GlossaryText text={t(item.note_key)} />
              </p>
            )}
            <p className="mt-1 text-sm text-muted-foreground">
              {sourceDate(item)} ·{" "}
              {t("evidence.retrieved", {
                time: formatVietnamTime(item.retrieved_at),
              })}
            </p>
            <SourceLink url={item.url} />
          </li>
        ))}
      </ul>
    </details>
  );
}
