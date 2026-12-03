import copy from "@/copy/vi.json";

type Params = Record<string, string | number>;

function flatten(
  value: unknown,
  prefix: string,
  out: Map<string, string>,
): void {
  if (typeof value === "string") {
    out.set(prefix, value);
    return;
  }
  if (value && typeof value === "object") {
    for (const [key, child] of Object.entries(value)) {
      flatten(child, prefix ? `${prefix}.${key}` : key, out);
    }
  }
}

const TEXTS = new Map<string, string>();
flatten(copy, "", TEXTS);

export interface GlossaryEntry {
  title: string;
  body: string;
  match: string[];
}

/** Glossary entries read directly from `vi.json`. */
export const GLOSSARY: Readonly<Record<string, GlossaryEntry>> = copy.glossary;

/** Every key in the copy file (used by the copy-key test). */
export const COPY_KEYS: ReadonlySet<string> = new Set(TEXTS.keys());

export function hasKey(key: string): boolean {
  return TEXTS.has(key);
}

/** Copy text for `key` with `{name}` placeholders filled. A missing key renders
 *  the key itself so the gap is visible; the Vitest copy check fails on it. */
export function t(key: string, params: Params = {}): string {
  const text = TEXTS.get(key) ?? key;
  return text.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in params ? String(params[name]) : match,
  );
}
