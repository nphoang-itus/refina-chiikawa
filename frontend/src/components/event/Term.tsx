import { useId, useState, type ReactNode } from "react";
import { CircleHelp } from "lucide-react";
import { useGlossary } from "@/components/Glossary";
import { t } from "@/copy/t";

/**
 * A trading term with its short explanation (`glossary.<id>.body`, F10): the
 * pointer shows it as a title on hover, a tap or Enter opens the explanation.
 */
export function Term({ id, children }: { id: string; children: ReactNode }) {
  const glossary = useGlossary();
  const [open, setOpen] = useState(false);
  const textId = useId();
  const text = t(`glossary.${id}.body`);
  return (
    <>
      <button
        type="button"
        title={text}
        aria-expanded={glossary ? undefined : open}
        aria-controls={glossary ? undefined : textId}
        onClick={() => (glossary ? glossary.openTerm(id) : setOpen((o) => !o))}
        className="-my-2 inline-flex min-h-11 cursor-help items-center gap-1 text-left underline decoration-dotted underline-offset-4"
      >
        {children}
        <CircleHelp aria-hidden className="size-3.5 shrink-0 opacity-60" />
      </button>
      {!glossary && (
        <span
          id={textId}
          hidden={!open}
          className="mt-1 block rounded-control bg-surface px-3 py-2 text-sm text-foreground shadow-card"
        >
          {text}
        </span>
      )}
    </>
  );
}
