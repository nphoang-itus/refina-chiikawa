import type { ReactNode } from "react";
import {
  ArrowRight,
  CircleSlash,
  Landmark,
  ListChecks,
  Lock,
  Scale,
  TextQuote,
} from "lucide-react";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { SectionHeader } from "@/components/home/SectionHeader";
import { Peep } from "@/components/Peep";

const FLOW_TINTS = [
  "bg-pop-sky",
  "bg-pop-yellow",
  "bg-pop-coral",
  "bg-pop-lilac",
  "bg-pop-sky",
];

const RULES: { icon: ReactNode; tint: string }[] = [
  { icon: <Landmark />, tint: "bg-pop-sky" },
  { icon: <TextQuote />, tint: "bg-pop-yellow" },
  { icon: <Scale />, tint: "bg-pop-lilac" },
  { icon: <ListChecks />, tint: "bg-pop-coral" },
  { icon: <CircleSlash />, tint: "bg-pop-sky" },
  { icon: <Lock />, tint: "bg-pop-yellow" },
];

/** How the check works: the pipeline and the rules behind a result. */
export function Solution() {
  return (
    <section
      id="solution"
      className="bg-band py-16 text-band-foreground lg:py-24"
    >
      <div className="mx-auto w-full max-w-6xl px-4 sm:px-6">
        <div className="flex items-end justify-between gap-8">
          <SectionHeader
            tone="band"
            eyebrow={t("solution.eyebrow")}
            title={t("solution.title")}
            lead={t("solution.lead")}
          />
          <span
            aria-hidden
            className="relative mr-6 hidden h-64 w-52 shrink-0 lg:block"
          >
            <span className="absolute inset-x-0 bottom-0 aspect-square rounded-full bg-pop-sky" />
            <Peep
              name="peep-standing-22"
              className="relative h-full w-full object-contain object-bottom"
            />
          </span>
        </div>

        <ol
          aria-label={t("solution.flow_label")}
          className="mt-12 grid gap-3 sm:grid-cols-2 lg:grid-cols-5"
        >
          {FLOW_TINTS.map((tint, index) => (
            <li
              key={index}
              className="relative rounded-[1.5rem] border border-white/10 bg-white/5 p-5"
            >
              <span
                aria-hidden
                className={cn(
                  "grid size-10 place-items-center rounded-full text-lg font-display font-extrabold text-foreground",
                  tint,
                )}
              >
                {index + 1}
              </span>
              <h3 className="mt-4 font-bold">
                {t(`solution.flow.title_${index + 1}`)}
              </h3>
              <p className="mt-1.5 text-sm text-band-foreground/75">
                {t(`solution.flow.body_${index + 1}`)}
              </p>
              {index < FLOW_TINTS.length - 1 && (
                <ArrowRight
                  aria-hidden
                  className="absolute top-1/2 -right-3 z-10 hidden size-6 -translate-y-1/2 rounded-full bg-band p-1 text-band-foreground/70 lg:block"
                />
              )}
            </li>
          ))}
        </ol>

        <ul className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {RULES.map(({ icon, tint }, index) => (
            <li
              key={index}
              className="rounded-[1.5rem] bg-surface p-6 text-foreground"
            >
              <span
                aria-hidden
                className={cn(
                  "grid size-11 place-items-center rounded-2xl [&_svg]:size-5",
                  tint,
                )}
              >
                {icon}
              </span>
              <h3 className="mt-4 text-lg font-bold">
                {t(`solution.rules.title_${index + 1}`)}
              </h3>
              <p className="mt-1.5 text-muted-foreground">
                {t(`solution.rules.body_${index + 1}`)}
              </p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
