import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export function Alert({
  tone = "info",
  children,
}: {
  tone?: "info" | "warning";
  children: ReactNode;
}) {
  return (
    <div
      role={tone === "warning" ? "alert" : "status"}
      className={cn(
        "rounded-md border px-4 py-3 text-base",
        tone === "warning"
          ? "border-warning bg-warning-soft"
          : "border-border bg-muted",
      )}
    >
      {children}
    </div>
  );
}
