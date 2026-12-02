import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { SectionHeader } from "@/components/home/SectionHeader";
import { Peep, type PeepName } from "@/components/Peep";

const BLOCKS: { key: string; peep: PeepName; tint: string }[] = [
  { key: "problem", peep: "peep-2", tint: "bg-pop-coral" },
  { key: "solution", peep: "peep-43", tint: "bg-pop-sky" },
  { key: "goal", peep: "peep-60", tint: "bg-pop-yellow" },
];

/** Problem, solution and goal (SPEC §1), as three bright tiles. */
export function About() {
  return (
    <section id="about" className="bg-sunken py-16 lg:py-24">
      <div className="mx-auto w-full max-w-6xl px-4 sm:px-6">
        <SectionHeader eyebrow={t("about.eyebrow")} title={t("about.title")} />
        <div className="mt-10 grid gap-4 md:grid-cols-3">
          {BLOCKS.map(({ key, peep, tint }) => (
            <article
              key={key}
              className={cn(
                "flex flex-col rounded-[2rem] p-6 text-foreground sm:p-8",
                tint,
              )}
            >
              <span className="block size-28 overflow-hidden rounded-full bg-surface">
                <Peep
                  name={peep}
                  className="h-full w-full scale-110 object-cover object-top pt-2"
                />
              </span>
              <h3 className="mt-6 text-2xl font-display font-extrabold tracking-tight">
                {t(`about.${key}_title`)}
              </h3>
              <p className="mt-3 text-lg leading-relaxed">
                {t(`about.${key}_body`)}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
