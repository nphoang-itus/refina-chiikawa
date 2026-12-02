import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

/** Centred status panel for waiting, busy and failed runs: never looks like a report. */
export function StateScreen({
  icon,
  title,
  children,
  actions,
  tone = "neutral",
}: {
  icon: ReactNode;
  title: string;
  children?: ReactNode;
  actions?: ReactNode;
  tone?: "neutral" | "warning";
}) {
  return (
    <div className="mx-auto flex max-w-md flex-col items-center py-6 text-center sm:py-10">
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
