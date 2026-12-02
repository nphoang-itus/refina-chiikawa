import { t } from "@/copy/t";

/** Own wordmark: a circle split into a solid half and its reflection. */
export function Logo() {
  return (
    <span className="inline-flex shrink-0 items-center gap-2 text-lg font-semibold tracking-tight whitespace-nowrap">
      <svg aria-hidden viewBox="0 0 32 32" className="size-7 shrink-0">
        <rect width="32" height="32" rx="9" className="fill-accent" />
        <path d="M16 7a9 9 0 0 0 0 18Z" className="fill-accent-foreground" />
        <path
          d="M16 7a9 9 0 0 1 0 18"
          fill="none"
          strokeWidth="2"
          className="stroke-accent-foreground"
        />
      </svg>
      {t("home.title")}
    </span>
  );
}
