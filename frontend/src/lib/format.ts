import { t } from "@/copy/t";

/** 2050000 → "2.050.000 đ". */
export function formatVnd(amount: number): string {
  const digits = Math.trunc(Math.abs(amount))
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return t("common.vnd", { amount: (amount < 0 ? "-" : "") + digits });
}

/** 1000 bp → "+10%", -2000 → "-20%" (one decimal only when needed, comma). */
export function formatRate(bp: number): string {
  const pct = (bp / 100).toFixed(bp % 100 === 0 ? 0 : 1).replace(".", ",");
  return `${bp > 0 ? "+" : ""}${pct}%`;
}

/** 25 → "25", 16.7 → "16,7". */
export function formatPct(value: number): string {
  return value.toFixed(value % 1 === 0 ? 0 : 1).replace(".", ",");
}

const VIETNAM_OFFSET_MS = 7 * 60 * 60 * 1000;
const pad = (n: number) => n.toString().padStart(2, "0");

/** UTC ISO → "HH:mm dd/MM/yyyy" in GMT+7. */
export function formatVietnamTime(iso: string): string {
  const d = new Date(new Date(iso).getTime() + VIETNAM_OFFSET_MS);
  return `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())} ${pad(d.getUTCDate())}/${pad(
    d.getUTCMonth() + 1,
  )}/${d.getUTCFullYear()}`;
}

/** "2026-07-10" → "10/07/2026". */
export function formatDate(isoDate: string): string {
  const [y, m, d] = isoDate.split("-");
  return `${d}/${m}/${y}`;
}

/** Parse a whole-VND input ("2.000.000", "2000000"); null if not a whole number. */
export function parseVnd(input: string): number | null {
  const cleaned = input.replace(/[.\s]/g, "");
  if (!/^\d{1,15}$/.test(cleaned)) return null;
  const value = Number(cleaned);
  return Number.isSafeInteger(value) ? value : null;
}
