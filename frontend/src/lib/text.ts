/** F3 input rules, mirrored from the server so the form can explain them early. */

/** NFC → LF → trim → collapse whitespace (F3 “Text normalisation”). */
export function normalizeText(text: string): string {
  return text
    .normalize("NFC")
    .replace(/\r\n?/g, "\n")
    .trim()
    .replace(/\s+/g, " ");
}

/** Unicode code points after NFC and trim. */
export function charCount(text: string): number {
  return [...text.normalize("NFC").trim()].length;
}

const URL_TOKEN = /^(?:https?:\/\/|www\.)\S+$/i;

export function isUrlOnly(text: string): boolean {
  const parts = text.trim().split(/\s+/).filter(Boolean);
  return parts.length > 0 && parts.every((part) => URL_TOKEN.test(part));
}

export type TextProblem = "too_short" | "too_long" | "url_only" | null;

export function textProblem(
  text: string,
  bounds: { text_min_chars: number; text_max_chars: number },
): TextProblem {
  const n = charCount(text);
  if (n > bounds.text_max_chars) return "too_long";
  if (isUrlOnly(text)) return "url_only";
  if (n < bounds.text_min_chars) return "too_short";
  return null;
}
