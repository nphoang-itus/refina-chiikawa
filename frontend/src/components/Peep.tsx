import { cn } from "@/lib/cn";

/*
 * Open Peeps by Pablo Stanley (CC0, openpeeps.com). Bundled SVGs, shown with
 * <img> so they stay inside the CSP. Decorative only: empty alt, aria-hidden.
 * Never placed next to a verdict or an outcome (no emotional cue).
 */
const FILES = import.meta.glob<string>("../assets/peeps/*.svg", {
  eager: true,
  import: "default",
  query: "?url",
});

export type PeepName =
  | "peep-2"
  | "peep-10"
  | "peep-13"
  | "peep-33"
  | "peep-34"
  | "peep-38"
  | "peep-43"
  | "peep-60"
  | "peep-63"
  | "peep-64"
  | "peep-92"
  | "peep-standing-16"
  | "peep-standing-22"
  | "peep-sitting-6";

function url(name: PeepName): string {
  return FILES[`../assets/peeps/${name}.svg`] ?? "";
}

export function Peep({
  name,
  className,
}: {
  name: PeepName;
  className?: string;
}) {
  return (
    <img
      src={url(name)}
      alt=""
      aria-hidden
      draggable={false}
      className={cn("pointer-events-none select-none", className)}
    />
  );
}

const AVATARS: PeepName[] = [
  "peep-13",
  "peep-33",
  "peep-92",
  "peep-63",
  "peep-34",
];

/** Same fictional author, same face: picked from the name, not stored. */
export function avatarFor(author: string): PeepName {
  let hash = 0;
  for (const char of author) hash = (hash * 31 + char.codePointAt(0)!) >>> 0;
  return AVATARS[hash % AVATARS.length];
}

/** A bust cropped into a circle on a tint. */
export function PeepAvatar({
  name,
  className,
}: {
  name: PeepName;
  className?: string;
}) {
  return (
    <span
      aria-hidden
      className={cn(
        "block shrink-0 overflow-hidden rounded-full bg-pop-sky",
        className,
      )}
    >
      <Peep
        name={name}
        className="h-full w-full origin-[50%_12%] scale-[1.7] object-cover object-top"
      />
    </span>
  );
}
