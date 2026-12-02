import type { ReactNode } from "react";
import { Check } from "lucide-react";
import { cn } from "@/lib/cn";

type Props = {
  name: string;
  checked: boolean;
  onChange: () => void;
  children: ReactNode;
  className?: string;
};

const focus =
  "has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring";

/** Native radio rendered as a pill. Several share a `name` to form a group. */
export function ChoiceChip({
  name,
  checked,
  onChange,
  children,
  className,
}: Props) {
  return (
    <label
      className={cn(
        "inline-flex min-h-11 cursor-pointer items-center gap-1.5 rounded-full border px-4 font-medium tabular-nums",
        "motion-safe:transition-colors motion-safe:duration-150",
        checked
          ? "border-accent bg-accent-soft text-accent"
          : "border-border-strong bg-surface hover:bg-sunken",
        focus,
        className,
      )}
    >
      <input
        type="radio"
        name={name}
        checked={checked}
        onChange={onChange}
        className="sr-only"
      />
      {checked && <Check aria-hidden className="-ml-1 size-4" />}
      {children}
    </label>
  );
}

/** Native radio rendered as a selectable card, with optional icon and hint. */
export function ChoiceCard({
  name,
  checked,
  onChange,
  children,
  icon,
  hint,
  className,
}: Props & { icon?: ReactNode; hint?: ReactNode }) {
  return (
    <label
      className={cn(
        "flex min-h-12 cursor-pointer items-center gap-3 rounded-control border bg-surface px-4 py-3",
        "motion-safe:transition-colors motion-safe:duration-150",
        checked
          ? "border-accent bg-accent-soft ring-1 ring-accent"
          : "border-border-strong hover:bg-sunken",
        focus,
        className,
      )}
    >
      <input
        type="radio"
        name={name}
        checked={checked}
        onChange={onChange}
        className="sr-only"
      />
      {icon && (
        <span
          aria-hidden
          className={cn(
            "grid size-10 shrink-0 place-items-center rounded-full [&_svg]:size-5",
            checked ? "bg-surface text-accent" : "bg-sunken text-foreground",
          )}
        >
          {icon}
        </span>
      )}
      <span className="min-w-0 flex-1">
        <span className="block font-medium">{children}</span>
        {hint && (
          <span className="block text-sm text-muted-foreground">{hint}</span>
        )}
      </span>
      <span
        aria-hidden
        className={cn(
          "grid size-5 shrink-0 place-items-center rounded-full border-2",
          checked ? "border-accent bg-accent" : "border-border-strong",
        )}
      >
        {checked && <span className="size-2 rounded-full bg-surface" />}
      </span>
    </label>
  );
}
