import { useEffect, useRef, useState } from "react";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { SectionHeader } from "@/components/home/SectionHeader";
import {
  GUIDE_ART,
  GUIDE_TINTS,
  type GuideFlow,
} from "@/components/home/GuideArt";

const FLOWS: { key: GuideFlow; label: string }[] = [
  { key: "practice", label: "home.practice" },
  { key: "check", label: "home.check" },
];

/**
 * Step-by-step guide: steps on the left, a sticky illustration on the right
 * that follows the step in the middle of the viewport (desktop). On phones
 * each step shows its own illustration above the text.
 */
export function Guide() {
  const [flow, setFlow] = useState<GuideFlow>("practice");
  const [active, setActive] = useState(0);
  const list = useRef<HTMLOListElement>(null);
  const arts = GUIDE_ART[flow];

  useEffect(() => {
    const items = list.current?.querySelectorAll<HTMLElement>("[data-step]");
    if (!items || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting)
            setActive(Number((entry.target as HTMLElement).dataset.step));
        }
      },
      { rootMargin: "-45% 0px -45% 0px" },
    );
    items.forEach((item) => observer.observe(item));
    return () => observer.disconnect();
  }, [flow]);

  return (
    <section id="guide" className="py-16 lg:py-28">
      <div className="mx-auto w-full max-w-6xl px-4 sm:px-6">
        <SectionHeader
          eyebrow={t("guide.eyebrow")}
          title={t("guide.title")}
          lead={t("guide.lead")}
        />
        {/* Two equal tabs: neither flow is primary. */}
        <div
          role="tablist"
          aria-label={t("guide.tabs")}
          className="mt-8 inline-flex gap-1 rounded-full bg-sunken p-1"
        >
          {FLOWS.map(({ key, label }) => (
            <button
              key={key}
              type="button"
              role="tab"
              id={`guide-tab-${key}`}
              aria-selected={flow === key}
              aria-controls="guide-steps"
              onClick={() => {
                setFlow(key);
                setActive(0);
              }}
              className={cn(
                "min-h-11 rounded-full px-5 font-medium motion-safe:transition-colors",
                flow === key
                  ? "bg-accent text-accent-foreground"
                  : "text-foreground hover:bg-surface",
              )}
            >
              {t(label)}
            </button>
          ))}
        </div>

        <div className="mt-10 lg:mt-4 lg:grid lg:grid-cols-2 lg:gap-16">
          <ol
            ref={list}
            id="guide-steps"
            role="tabpanel"
            aria-labelledby={`guide-tab-${flow}`}
            className="space-y-12 lg:space-y-0"
          >
            {arts.map((Art, index) => (
              <li
                key={`${flow}-${index}`}
                data-step={index}
                className="lg:flex lg:min-h-[70vh] lg:items-center"
              >
                <div
                  aria-hidden
                  className={cn(
                    "mb-6 flex aspect-[5/4] items-center justify-center rounded-[2rem] p-6 sm:p-10 lg:hidden",
                    GUIDE_TINTS[index % GUIDE_TINTS.length],
                  )}
                >
                  <Art />
                </div>
                <div
                  className={cn(
                    "motion-safe:transition-opacity motion-safe:duration-150",
                    index !== active && "lg:opacity-40",
                  )}
                >
                  <p className="inline-flex rounded-full bg-accent-soft px-3 py-1 text-sm font-semibold text-accent-strong">
                    {t("guide.step", { n: index + 1 })}
                  </p>
                  <h3 className="mt-4 font-display text-2xl font-bold tracking-tight sm:text-3xl">
                    {t(`guide.${flow}.title_${index + 1}`)}
                  </h3>
                  <p className="mt-3 max-w-md text-lg text-muted-foreground">
                    {t(`guide.${flow}.body_${index + 1}`)}
                  </p>
                </div>
              </li>
            ))}
          </ol>

          <div aria-hidden className="hidden lg:block">
            <div className="sticky top-[calc(50vh-15rem)] h-[30rem]">
              {arts.map((Art, index) => (
                <div
                  key={`${flow}-${index}`}
                  className={cn(
                    "absolute inset-0 flex items-center justify-center rounded-[2rem] p-10 motion-safe:transition-opacity motion-safe:duration-150",
                    GUIDE_TINTS[index % GUIDE_TINTS.length],
                    index === active ? "opacity-100" : "opacity-0",
                  )}
                >
                  <Art />
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
