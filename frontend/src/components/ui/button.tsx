import type { AnchorHTMLAttributes, ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

type Variant = "solid" | "outline" | "ghost" | "link" | "danger";
type Size = "md" | "lg";

const VARIANTS: Record<Variant, string> = {
  solid:
    "bg-accent text-accent-foreground hover:bg-accent/85 active:bg-accent/80",
  outline: "border border-border bg-surface text-foreground hover:bg-sunken",
  ghost: "text-foreground hover:bg-sunken",
  link: "text-accent underline underline-offset-4 hover:decoration-2",
  danger: "border border-danger bg-surface text-danger hover:bg-sunken",
};

const SIZES: Record<Size, string> = {
  md: "min-h-11 px-5",
  lg: "min-h-12 px-6 text-base",
};

export function buttonClass({
  variant = "solid",
  size = "md",
  className,
}: { variant?: Variant; size?: Size; className?: string } = {}) {
  return cn(
    "inline-flex min-w-11 items-center justify-center gap-2 rounded-full text-base font-medium",
    "motion-safe:transition-colors motion-safe:duration-150",
    "disabled:cursor-not-allowed disabled:opacity-50 [&_svg]:size-5 [&_svg]:shrink-0",
    variant === "link" ? "min-h-11" : SIZES[size],
    VARIANTS[variant],
    className,
  );
}

export function Button({
  variant,
  size,
  className,
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  size?: Size;
}) {
  return (
    <button
      type={type}
      className={buttonClass({ variant, size, className })}
      {...props}
    />
  );
}

/** A link styled as a button (navigation stays an `<a>`). */
export function ButtonLink({
  variant,
  size,
  className,
  ...props
}: AnchorHTMLAttributes<HTMLAnchorElement> & {
  variant?: Variant;
  size?: Size;
}) {
  return <a className={buttonClass({ variant, size, className })} {...props} />;
}
