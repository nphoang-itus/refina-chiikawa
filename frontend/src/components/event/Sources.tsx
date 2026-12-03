import { useState } from "react";
import { ExternalLink, Quote } from "lucide-react";
import type { components } from "@/api/schema";
import { GlossaryText } from "@/components/Glossary";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";

type Source = components["schemas"]["SourceOut"];
type Sentence = components["schemas"]["Sentence"];

/** Only `https:` links are rendered as links (F10, UI-DESIGN rendering rule). */
function safeUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  try {
    return new URL(url).protocol === "https:" ? url : null;
  } catch {
    return null;
  }
}

/** Cited sentences: each with chips (publisher, kind, date) that open the
 *  exact excerpt and the link. */
export function CitedSentences({
  sentences,
  sources,
}: {
  sentences: Sentence[];
  sources: Source[];
}) {
  return (
    <ul className="space-y-4">
      {sentences.map((sentence, index) => (
        <CitedSentence
          key={index}
          sentence={sentence}
          sources={sentence.sources
            .map((id) => sources.find((s) => s.id === id))
            .filter((s): s is Source => s !== undefined)}
        />
      ))}
    </ul>
  );
}

function CitedSentence({
  sentence,
  sources,
}: {
  sentence: Sentence;
  sources: Source[];
}) {
  const [open, setOpen] = useState<string | null>(null);
  const shown = sources.find((s) => s.id === open);
  const link = shown ? safeUrl(shown.url) : null;
  return (
    <li>
      <p>
        <GlossaryText text={sentence.text} />
      </p>
      <div
        className="mt-2 flex flex-wrap gap-1.5"
        aria-label={t("event.sources_label")}
        role="group"
      >
        {sources.map((source) => (
          <button
            key={source.id}
            type="button"
            aria-expanded={open === source.id}
            onClick={() => setOpen(open === source.id ? null : source.id)}
            className={cn(
              "inline-flex min-h-11 cursor-pointer flex-wrap items-center gap-x-1.5 rounded-3xl border px-3 py-1 text-left text-sm motion-safe:transition-colors",
              open === source.id
                ? "border-accent bg-accent-soft text-accent-strong"
                : "border-border bg-surface hover:bg-sunken",
            )}
          >
            <span className="font-medium">{source.publisher}</span>
            <span className="text-muted-foreground">
              · {t(`event.source_${source.kind}`)} ·{" "}
              {source.published_at
                ? formatDate(source.published_at)
                : t("event.source_no_date")}
            </span>
          </button>
        ))}
      </div>
      {shown && (
        <div className="mt-2 rounded-control border border-border bg-surface p-4">
          <p className="flex items-center gap-1.5 text-sm text-muted-foreground">
            <Quote aria-hidden className="size-4" />
            {t("event.excerpt")}
          </p>
          <blockquote className="mt-1 border-l-2 border-accent pl-3 italic">
            <GlossaryText text={shown.excerpt} />
          </blockquote>
          {shown.published_at_note && (
            <p className="mt-2 text-sm text-muted-foreground">
              <GlossaryText text={shown.published_at_note} />
            </p>
          )}
          {link && (
            <a
              href={link}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-2 inline-flex min-h-11 items-center gap-1.5 text-accent underline-offset-4 hover:underline"
            >
              {t("event.source_open")}
              <ExternalLink aria-hidden className="size-4" />
            </a>
          )}
        </div>
      )}
    </li>
  );
}
