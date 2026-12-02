/** Review API types, generated from the backend schema (F3 contract). */
import type { components } from "@/api/schema";

type Schemas = components["schemas"];
export type Report = Schemas["Report"];
export type ReportClaim = Schemas["ClaimOut"];
export type Evidence = Schemas["EvidenceOut"];
export type Stage = Schemas["Stage"];
export type Verdict = NonNullable<ReportClaim["verdict"]>;
export type RunError = Schemas["ErrorDetail"];
export type ReviewState =
  Schemas["Running"] | Schemas["Done"] | Schemas["Failed"];
export type StartResponse = Schemas["Started"] | Schemas["Reused"];

export const STAGES: readonly Stage[] = [
  "analysing",
  "searching",
  "reading",
  "preparing",
];
