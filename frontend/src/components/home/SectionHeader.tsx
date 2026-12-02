import { cn } from "@/lib/cn";

/** Eyebrow, large display title and lead for a home section. */
export function SectionHeader({
  eyebrow,
  title,
  lead,
  tone = "light",
  className,
}: {
  eyebrow: string;
  title: string;
  lead?: string;
  tone?: "light" | "band";
  className?: string;
}) {
  return (
    <div className={cn("max-w-3xl", className)}>
      <p
        className={cn(
          "text-sm font-semibold tracking-wide uppercase",
          tone === "band" ? "text-pop-sky" : "text-accent",
        )}
      >
        {eyebrow}
      </p>
      <h2 className="mt-3 text-3xl leading-tight font-display font-extrabold tracking-tight sm:text-4xl lg:text-5xl">
        {title}
      </h2>
      {lead && (
        <p
          className={cn(
            "mt-4 text-lg",
            tone === "band"
              ? "text-band-foreground/80"
              : "text-muted-foreground",
          )}
        >
          {lead}
        </p>
      )}
    </div>
  );
}
