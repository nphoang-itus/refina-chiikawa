import type { ReactNode } from "react";
import { Peep, type PeepName } from "@/components/Peep";
import { cn } from "@/lib/cn";

/** Centred status panel for waiting, busy and failed runs: never looks like a report. */
export function StateScreen({
  icon,
  title,
  children,
  actions,
  tone = "neutral",
  peep,
}: {
  icon: ReactNode;
  /** Optional character above the title; the icon then sits as a badge. */
  peep?: PeepName;
  title: string;
  children?: ReactNode;
  actions?: ReactNode;
  tone?: "neutral" | "warning";
}) {
  return (
    <div className="mx-auto flex max-w-md flex-col items-center py-6 text-center sm:py-10">
      {peep ? (
        <span aria-hidden className="relative block size-40">
          <span
            className={cn(
              "absolute inset-0 overflow-hidden rounded-full",
              tone === "warning" ? "bg-warning-soft" : "bg-pop-sky",
            )}
          >
            <Peep
              name={peep}
              className="h-full w-full object-contain object-bottom pt-4"
            />
          </span>
          <span
            className={cn(
              "absolute right-0 bottom-1 grid size-12 place-items-center rounded-full border-4 border-background [&_svg]:size-6",
              tone === "warning"
                ? "bg-warning-soft text-warning-ink"
                : "bg-accent text-accent-foreground",
            )}
          >
            {icon}
          </span>
        </span>
      ) : (
        <span
          aria-hidden
          className={cn(
            "grid size-16 place-items-center rounded-full [&_svg]:size-8",
            tone === "warning"
              ? "bg-warning-soft text-warning-ink"
              : "bg-accent-soft text-accent",
          )}
        >
          {icon}
        </span>
      )}
      <h1 className="mt-5 text-2xl font-semibold tracking-tight">{title}</h1>
      {children && (
        <div className="mt-3 w-full text-muted-foreground">{children}</div>
      )}
      {actions && (
        <div className="mt-6 flex w-full flex-col gap-2 sm:w-auto sm:flex-row sm:justify-center">
          {actions}
        </div>
      )}
    </div>
  );
}
