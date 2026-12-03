import { Circle, CircleCheck, CircleDot } from "lucide-react";
import type { MasteryLevel } from "@/api/client";
import { GlossaryText } from "@/components/Glossary";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";

const ICON = {
  new: Circle,
  learning: CircleDot,
  understood: CircleCheck,
} as const;

/** Mastery as one of three text labels with an icon (F9): never a number,
 *  bar or grade, and not colour alone. */
export function MasteryLabel({ level }: { level: MasteryLevel }) {
  const Icon = ICON[level];
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-0.5 text-sm font-medium",
        level === "new" && "bg-sunken text-muted-foreground",
        level === "learning" && "bg-pop-yellow/40 text-foreground",
        level === "understood" && "bg-accent-soft text-accent-strong",
      )}
    >
      <Icon aria-hidden className="size-4" />
      {t(`mastery.${level}`)}
    </span>
  );
}

/** Topic list with labels and the fixed mastery note (SPEC §7). */
export function MasteryList({
  topics,
}: {
  topics: { id: string; title: string; mastery: MasteryLevel }[];
}) {
  return (
    <>
      <ul className="divide-y divide-border">
        {topics.map((topic) => (
          <li
            key={topic.id}
            className="flex items-center justify-between gap-3 py-3 first:pt-0"
          >
            <span>{topic.title}</span>
            <MasteryLabel level={topic.mastery} />
          </li>
        ))}
      </ul>
      <p className="mt-3 text-muted-foreground">
        <GlossaryText text={t("mastery.note")} />
      </p>
    </>
  );
}
