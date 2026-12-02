import type { HTMLAttributes } from "react";
import { cn } from "@/lib/cn";

type Tone = "surface" | "sunken" | "outline";

const TONES: Record<Tone, string> = {
  surface: "border border-border bg-surface shadow-card",
  sunken: "bg-sunken",
  outline: "border border-border bg-surface/60",
};

export function cardClass(tone: Tone = "surface", className?: string) {
  return cn("rounded-card p-4 sm:p-6", TONES[tone], className);
}

export function Card({
  tone,
  className,
  ...props
}: HTMLAttributes<HTMLDivElement> & { tone?: Tone }) {
  return <div className={cardClass(tone, className)} {...props} />;
}
