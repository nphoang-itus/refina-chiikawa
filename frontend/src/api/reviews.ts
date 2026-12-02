/**
 * Review API types from the F3 contract. The backend endpoints arrive with P6.13;
 * once `schema.d.ts` contains them these aliases switch to the generated types.
 */

export type Verdict =
  "confirmed" | "refuted" | "conflicting" | "not_enough_evidence";
export type Stage = "analysing" | "searching" | "reading" | "preparing";
export const STAGES: readonly Stage[] = [
  "analysing",
  "searching",
  "reading",
  "preparing",
];
export type Authority =
  "regulator" | "exchange" | "depository" | "issuer" | "press";

export interface Evidence {
  url: string;
  title: string;
  authority: Authority;
  date: string | null;
  date_kind: "published" | "event" | "unknown";
  retrieved_at: string;
  stance: "supports" | "refutes";
  sentence_ids: number[];
  excerpt: string;
  role: "decisive" | "context";
  note_key: string | null;
}

export interface ReportClaim {
  id: string;
  text: string;
  original_span: string;
  type: "fact" | "opinion" | "forecast";
  checked: boolean;
  verdict: Verdict | null;
  explanation: string | null;
  explanation_key: string | null;
  leak_note_key: string | null;
  evidence: Evidence[];
}

export interface Report {
  id: string;
  prior_id: string | null;
  checked_at: string;
  status: "done" | "incomplete";
  coverage: "complete" | "partial" | "unavailable";
  source_mode: "live" | "cache" | "sample" | "curated";
  summary: { key: string; counts: Record<string, number> };
  checked_sources: {
    url: string;
    title: string;
    authority: Authority;
    read: boolean;
    read_via: "fetch" | "search_text";
  }[];
  limitations: { code: string; detail_key: string }[];
  claims: ReportClaim[];
  persuasion_signals: { type: string; span: string; explanation_key: string }[];
  consequence_question: boolean;
}

export interface RunError {
  code: string;
  reason?: string;
  message_key: string;
}

export type ReviewState =
  | { state: "running"; stage: Stage }
  | { state: "done"; report: Report }
  | { state: "failed"; error: RunError };

export interface StartResponse {
  report_id: string;
  reused: boolean;
  state: "running" | "done";
  stage?: Stage;
}
