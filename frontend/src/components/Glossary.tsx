import {
  createContext,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { BookOpen } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/sheet";
import { GLOSSARY, t } from "@/copy/t";
import { GLOSSARY_GROUPS, splitGlossaryTerms } from "@/lib/glossary";

type GlossaryModal = { kind: "term"; id: string } | { kind: "list" } | null;

interface GlossaryContextValue {
  openTerm: (id: string) => void;
  openList: () => void;
}

const GlossaryContext = createContext<GlossaryContextValue | null>(null);

export function useGlossary(): GlossaryContextValue | null {
  return useContext(GlossaryContext);
}

/** Provides one shared glossary sheet for inline terms and `help.glossary`. */
export function GlossaryProvider({ children }: { children: ReactNode }) {
  const [modal, setModal] = useState<GlossaryModal>(null);
  const value = useMemo<GlossaryContextValue>(
    () => ({
      openTerm: (id) => setModal({ kind: "term", id }),
      openList: () => setModal({ kind: "list" }),
    }),
    [],
  );

  const title =
    modal?.kind === "term"
      ? t(`glossary.${modal.id}.title`)
      : t("help.glossary");

  return (
    <GlossaryContext.Provider value={value}>
      {children}
      <Sheet open={modal !== null} title={title} onClose={() => setModal(null)}>
        {modal?.kind === "term" && (
          <div>
            <p className="text-base leading-relaxed">
              {t(`glossary.${modal.id}.body`)}
            </p>
            <Button
              variant="outline"
              className="mt-5"
              onClick={() => setModal({ kind: "list" })}
            >
              <BookOpen aria-hidden />
              {t("help.glossary")}
            </Button>
          </div>
        )}
        {modal?.kind === "list" && (
          <div className="space-y-6">
            {GLOSSARY_GROUPS.map((group) => (
              <section key={group.key}>
                <h3 className="text-base font-semibold text-foreground">
                  {t(group.key)}
                </h3>
                <dl className="mt-2 divide-y divide-border">
                  {group.terms
                    .filter((id) => id in GLOSSARY)
                    .map((id) => (
                      <div key={id} className="py-2.5">
                        <dt className="font-medium">
                          {t(`glossary.${id}.title`)}
                        </dt>
                        <dd className="mt-0.5 text-muted-foreground">
                          {t(`glossary.${id}.body`)}
                        </dd>
                      </div>
                    ))}
                </dl>
              </section>
            ))}
          </div>
        )}
      </Sheet>
    </GlossaryContext.Provider>
  );
}

/** Button opening the grouped glossary list (`help.glossary`, F1). */
export function GlossaryButton() {
  const ctx = useGlossary();
  if (!ctx) return null;
  return (
    <Button
      variant="outline"
      data-tour="glossary-button"
      onClick={ctx.openList}
    >
      <BookOpen aria-hidden />
      {t("help.glossary")}
    </Button>
  );
}

/**
 * Renders plain text with the first occurrence of each matched glossary term
 * turned into an interactive button (never HTML from data, F1).
 */
export function GlossaryText({ text }: { text: string }) {
  const ctx = useGlossary();
  const segments = useMemo(() => splitGlossaryTerms(text), [text]);

  if (segments.length === 0) return null;
  if (!ctx) return <>{text}</>;

  return (
    <>
      {segments.map((segment, index) =>
        segment.type === "text" ? (
          segment.text
        ) : (
          <button
            key={`${segment.id}-${index}`}
            type="button"
            data-term={segment.id}
            title={t(`glossary.${segment.id}.body`)}
            onClick={() => ctx.openTerm(segment.id)}
            className="inline cursor-pointer rounded-sm -my-2.5 py-2.5 text-left font-medium text-foreground underline decoration-accent decoration-dotted underline-offset-4 hover:text-accent focus-visible:outline-2 focus-visible:outline-ring"
          >
            {segment.text}
          </button>
        ),
      )}
    </>
  );
}
