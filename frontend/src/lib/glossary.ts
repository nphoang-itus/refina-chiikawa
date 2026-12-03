import { GLOSSARY } from "@/copy/t";

export type GlossarySegment =
  { type: "text"; text: string } | { type: "term"; id: string; text: string };

export const GLOSSARY_GROUPS: readonly {
  key: string;
  terms: readonly string[];
}[] = [
  {
    key: "help.glossary_prices",
    terms: [
      "stock",
      "ticker",
      "exchange",
      "session",
      "reference",
      "ceiling",
      "floor",
      "open",
      "close",
      "high",
      "low",
      "price_chart",
      "candle",
      "market_index",
    ],
  },
  {
    key: "help.glossary_orders",
    terms: ["lot", "tick", "lo", "ato", "atc", "order_fill"],
  },
  {
    key: "help.glossary_fees",
    terms: [
      "settlement",
      "broker_fee",
      "sale_tax",
      "virtual_money",
      "allocation",
    ],
  },
  {
    key: "help.glossary_sources",
    terms: ["primary_source", "press", "disclosure"],
  },
];

interface Matcher {
  id: string;
  regex: RegExp;
}

const escapeRegex = (value: string) =>
  value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

const MATCHERS: Matcher[] = Object.entries(GLOSSARY).flatMap(([id, entry]) =>
  entry.match.map((word) => {
    const normalized = word.normalize("NFC");
    // Acronym/code matches such as LO, ATO, ATC, HOSE stay case-sensitive so
    // common Vietnamese words ("lo lắng") are never misread as order types.
    const caseSensitive = normalized !== normalized.toLocaleLowerCase("vi");
    return {
      id,
      regex: new RegExp(
        `(?<![\\p{L}\\p{N}_])${escapeRegex(normalized)}(?![\\p{L}\\p{N}_])`,
        caseSensitive ? "gu" : "giu",
      ),
    };
  }),
);

/**
 * Find the first occurrence of each glossary term in plain text using the
 * `match` words from `vi.json`, keeping longer overlapping matches first.
 */
export function splitGlossaryTerms(text: string): GlossarySegment[] {
  if (!text) return [];
  const normalized = text.normalize("NFC");
  const candidates: { start: number; end: number; id: string }[] = [];

  for (const { id, regex } of MATCHERS) {
    regex.lastIndex = 0;
    for (const hit of normalized.matchAll(regex)) {
      if (hit.index === undefined) continue;
      candidates.push({
        start: hit.index,
        end: hit.index + hit[0].length,
        id,
      });
    }
  }

  candidates.sort((a, b) => a.start - b.start || b.end - a.end);

  const segments: GlossarySegment[] = [];
  const seen = new Set<string>();
  let cursor = 0;

  for (const candidate of candidates) {
    if (candidate.start < cursor || seen.has(candidate.id)) continue;
    if (candidate.start > cursor) {
      segments.push({
        type: "text",
        text: normalized.slice(cursor, candidate.start),
      });
    }
    segments.push({
      type: "term",
      id: candidate.id,
      text: normalized.slice(candidate.start, candidate.end),
    });
    cursor = candidate.end;
    seen.add(candidate.id);
  }

  if (cursor < normalized.length) {
    segments.push({ type: "text", text: normalized.slice(cursor) });
  }
  return segments;
}
