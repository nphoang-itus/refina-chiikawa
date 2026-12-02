import { Check } from "lucide-react";
import { cn } from "@/lib/cn";

export type StepStatus = "done" | "active" | "waiting";
export type Step = { key: string; label: string; status: StepStatus };

/** Static step markers: they change only when `status` changes. No timers. */
function Marker({ status, index }: { status: StepStatus; index: number }) {
  return (
    <span
      aria-hidden
      className={cn(
        "grid size-8 shrink-0 place-items-center rounded-full border-2 text-sm font-semibold tabular-nums",
        status === "done" && "border-accent bg-accent text-accent-foreground",
        status === "active" &&
          "border-accent bg-surface text-accent ring-4 ring-accent-soft",
        status === "waiting" &&
          "border-border-strong bg-surface text-muted-foreground",
      )}
    >
      {status === "done" ? <Check className="size-4" /> : index + 1}
    </span>
  );
}

/** Vertical list of steps with a connector line (waiting screen). */
export function VerticalStepper({
  steps,
  stateLabel,
}: {
  steps: Step[];
  stateLabel: (status: StepStatus) => string;
}) {
  return (
    <ol className="relative">
      {steps.map((step, index) => (
        <li
          key={step.key}
          aria-current={step.status === "active" ? "step" : undefined}
          className="relative flex min-h-16 gap-4 pb-4 last:min-h-0 last:pb-0"
        >
          {index < steps.length - 1 && (
            <span
              aria-hidden
              className={cn(
                "absolute top-9 bottom-1 left-[15px] w-0.5 rounded-full",
                step.status === "done" ? "bg-accent" : "bg-border",
              )}
            />
          )}
          <Marker status={step.status} index={index} />
          <div className="pt-0.5">
            <p
              className={cn(
                step.status === "waiting"
                  ? "text-muted-foreground"
                  : "font-semibold",
              )}
            >
              {step.label}
            </p>
            <p className="text-sm text-muted-foreground">
              {stateLabel(step.status)}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}

/** Compact horizontal progress; reached steps can be reopened (practice). */
export function HorizontalStepper({
  steps,
  label,
}: {
  steps: (Step & { onSelect?: () => void })[];
  label: string;
}) {
  return (
    <nav aria-label={label}>
      <ol className="flex gap-1">
        {steps.map((step, index) => {
          const inner = (
            <>
              <span
                aria-hidden
                className={cn(
                  "block h-1 w-full rounded-full",
                  step.status === "waiting" ? "bg-border" : "bg-accent",
                )}
              />
              <span
                className={cn(
                  "mt-1.5 block truncate text-sm",
                  step.status === "active"
                    ? "font-semibold text-foreground"
                    : "text-muted-foreground",
                )}
              >
                <span className="sr-only">{index + 1}. </span>
                {step.label}
              </span>
            </>
          );
          return (
            <li
              key={step.key}
              className="min-w-0 flex-1"
              aria-current={step.status === "active" ? "step" : undefined}
            >
              {step.onSelect && step.status !== "waiting" ? (
                <button
                  type="button"
                  onClick={step.onSelect}
                  className="flex min-h-11 w-full cursor-pointer flex-col rounded-sm text-left"
                >
                  {inner}
                </button>
              ) : (
                <span className="block min-h-11">{inner}</span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
