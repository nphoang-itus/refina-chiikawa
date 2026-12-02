import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

/** Small neutral label (for example “Tình huống hư cấu”, a status). */
export function Badge({
  icon,
  tone = "neutral",
  children,
  className,
}: {
  icon?: ReactNode;
  tone?: "neutral" | "accent" | "warning";
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-sm font-medium [&_svg]:size-4 [&_svg]:shrink-0",
        tone === "neutral" && "bg-sunken text-muted-foreground",
        tone === "accent" && "bg-accent-soft text-accent",
        tone === "warning" && "bg-warning-soft text-warning-ink",
        className,
      )}
    >
      {icon}
      {children}
    </span>
  );
}
