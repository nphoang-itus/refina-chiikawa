import { useId, useState, type ReactNode } from "react";
import { CircleHelp } from "lucide-react";
import { t } from "@/copy/t";

/**
 * A trading term with its short explanation (`glossary.<id>.body`, F10): the
 * pointer shows it as a title on hover, a tap or Enter shows it in place.
 * Shown in the flow, not floating, so it never covers the form or overflows.
 */
export function Term({ id, children }: { id: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const textId = useId();
  const text = t(`glossary.${id}.body`);
  return (
    <>
      <button
        type="button"
        title={text}
        aria-expanded={open}
        aria-controls={textId}
        onClick={() => setOpen((o) => !o)}
        className="-my-2 inline-flex min-h-11 cursor-help items-center gap-1 text-left underline decoration-dotted underline-offset-4"
      >
        {children}
        <CircleHelp aria-hidden className="size-3.5 shrink-0 opacity-60" />
      </button>
      <span
        id={textId}
        hidden={!open}
        className="mt-1 block rounded-control bg-surface px-3 py-2 text-sm text-foreground shadow-card"
      >
        {text}
      </span>
    </>
  );
}
