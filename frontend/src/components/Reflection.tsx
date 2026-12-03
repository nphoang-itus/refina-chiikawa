import { Sparkles } from "lucide-react";
import type { PracticeResponse } from "@/api/client";
import { GlossaryText } from "@/components/Glossary";
import { t } from "@/copy/t";

/** The reflection on the user's reason (F2), with the curated label when it
 *  did not come from the AI. Shared by fictional and real-event practice. */
export function ReflectionBlock({ response }: { response: PracticeResponse }) {
  const reflection = response.reflection;
  if (!reflection) return null;
  const label =
    response.reflection_mode === "curated"
      ? response.fallback_reason === "ai_unavailable"
        ? t("practice.curated_ai_down")
        : t("practice.curated")
      : null;
  return (
    <div
      className="mt-4 rounded-card bg-tint-butter/70 p-5 sm:p-6"
      aria-live="polite"
    >
      <h3 className="flex items-center gap-2 font-semibold">
        <Sparkles aria-hidden className="size-5" />
        {t("practice.reflection_title")}
      </h3>
      {label && <p className="mt-1 text-sm text-muted-foreground">{label}</p>}
      {reflection.span && (
        <p className="mt-3">
          <mark className="rounded bg-surface px-1.5 py-0.5 text-foreground">
            {t("common.quote", { text: reflection.span })}
          </mark>
        </p>
      )}
      <p className="mt-3">
        <GlossaryText text={reflection.text} />
      </p>
      <p className="mt-3 text-lg font-semibold">
        <GlossaryText text={reflection.question} />
      </p>
      <p className="mt-4 text-sm text-muted-foreground">
        {t("practice.change_hint")}
      </p>
    </div>
  );
}
