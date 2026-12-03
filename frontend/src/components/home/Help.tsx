import { Plus } from "lucide-react";
import { t } from "@/copy/t";
import { SectionHeader } from "@/components/home/SectionHeader";
import { Peep } from "@/components/Peep";

const GROUPS: { key: string; count: number }[] = [
  { key: "general", count: 2 },
  { key: "practice", count: 5 },
  { key: "learn", count: 3 },
  { key: "check", count: 4 },
  { key: "account", count: 3 },
  { key: "data", count: 2 },
];

/** Questions and answers at the bottom of home (`#/help`). */
export function Help() {
  return (
    <section id="help" className="py-16 lg:py-24">
      <div className="mx-auto grid w-full max-w-6xl gap-10 px-4 sm:px-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] lg:gap-16">
        <div>
          <div className="lg:sticky lg:top-28">
            <SectionHeader
              eyebrow={t("help.eyebrow")}
              title={t("help.title")}
              lead={t("help.lead")}
            />
            <span
              aria-hidden
              className="relative mt-10 hidden h-72 w-56 lg:block"
            >
              <span className="absolute inset-x-0 bottom-0 aspect-square rounded-full bg-pop-yellow" />
              <Peep
                name="peep-standing-16"
                className="relative h-full w-full object-contain object-bottom"
              />
            </span>
          </div>
        </div>
        <div className="space-y-10">
          {GROUPS.map(({ key, count }) => (
            <div key={key}>
              <h3 className="text-sm font-semibold tracking-wide text-muted-foreground uppercase">
                {t(`help.group_${key}`)}
              </h3>
              <div className="mt-3 divide-y divide-border border-y border-border">
                {Array.from({ length: count }, (_, i) => (
                  <details key={i} className="group">
                    <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 py-4 text-lg font-semibold [&::-webkit-details-marker]:hidden">
                      {t(`help.${key}.q_${i + 1}`)}
                      <span
                        aria-hidden
                        className="grid size-9 shrink-0 place-items-center rounded-full bg-sunken group-open:bg-accent group-open:text-accent-foreground"
                      >
                        <Plus className="size-4 group-open:rotate-45 motion-safe:transition-transform" />
                      </span>
                    </summary>
                    <p className="max-w-2xl pb-5 text-muted-foreground">
                      {t(`help.${key}.a_${i + 1}`)}
                    </p>
                  </details>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
