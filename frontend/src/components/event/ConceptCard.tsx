import { useState } from "react";
import { CircleCheck, CircleX, Lightbulb } from "lucide-react";
import type { components } from "@/api/schema";
import { GlossaryText } from "@/components/Glossary";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ChoiceCard } from "@/components/ui/choice";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";

export type Concept = components["schemas"]["Concept"];
type Level = components["schemas"]["Level"];

/** Concepts already shown in this page session (F10: a card is shown once). */
const shown = new Set<string>();

/** A concept is introduced while its topic is `new` and it was not shown yet. */
export function needsConcept(
  concept: Concept | undefined,
  mastery: Record<string, Level>,
): concept is Concept {
  return (
    !!concept &&
    !shown.has(concept.id) &&
    (mastery[concept.topic_id] ?? "new") === "new"
  );
}

/**
 * A short explanation and one check question (F10 “Concept introductions”).
 * Answered here only: nothing is sent and mastery does not change.
 */
export function ConceptCard({
  concept,
  onDone,
}: {
  concept: Concept;
  onDone?: () => void;
}) {
  const [picked, setPicked] = useState<string | null>(null);
  const check = concept.check;
  const chosen = check.options.find((o) => o.id === picked);
  const correct = check.options.find((o) => o.correct);
  return (
    <Card className="border-accent/40 bg-tint-butter/60">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <Lightbulb aria-hidden className="size-5" />
        {t(`concept.${concept.id}.title`)}
      </h2>
      <p className="mt-2">
        <GlossaryText text={t(`concept.${concept.id}.body`)} />
      </p>

      <fieldset className="mt-5">
        <legend className="text-sm font-medium text-muted-foreground">
          {t("concept.check_title")}
        </legend>
        <p className="mt-1 font-semibold">
          <GlossaryText text={check.text} />
        </p>
        <div className="mt-3 grid gap-2">
          {check.options.map((option) => (
            <ChoiceCard
              key={option.id}
              name={`concept-${concept.id}`}
              checked={picked === option.id}
              onChange={() => setPicked(option.id)}
            >
              {option.text}
            </ChoiceCard>
          ))}
        </div>
      </fieldset>

      {chosen && (
        <div className="mt-4 space-y-2" aria-live="polite">
          <p
            className={cn(
              "inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-semibold",
              chosen.correct
                ? "bg-accent-soft text-accent-strong"
                : "bg-warning-soft text-warning-ink",
            )}
          >
            {chosen.correct ? (
              <CircleCheck aria-hidden className="size-5" />
            ) : (
              <CircleX aria-hidden className="size-5" />
            )}
            {t(chosen.correct ? "quiz.correct" : "quiz.incorrect")}
          </p>
          <p>
            <GlossaryText text={chosen.explanation} />
          </p>
          {!chosen.correct && correct && (
            <p className="rounded-control bg-surface p-3">
              <span className="block text-sm text-muted-foreground">
                {t("quiz.correct_answer")}
              </span>
              <span className="font-medium">
                <GlossaryText text={correct.text} />
              </span>
            </p>
          )}
        </div>
      )}
      <p className="mt-4 text-sm text-muted-foreground">
        {t("concept.check_note")}
      </p>

      {onDone && (
        <Button
          variant="outline"
          className="mt-4"
          onClick={() => {
            shown.add(concept.id);
            onDone();
          }}
        >
          {t("concept.continue")}
        </Button>
      )}
    </Card>
  );
}

/** For cards shown without a continue step (the result): mark them shown. */
export function markConceptShown(id: string): void {
  shown.add(id);
}
