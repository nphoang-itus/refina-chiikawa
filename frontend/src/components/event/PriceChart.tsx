import { useId, useState, type KeyboardEvent, type PointerEvent } from "react";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatDate, formatPct, formatVnd } from "@/lib/format";
import type { Session } from "@/lib/eventMaths";

export type Marker = {
  date: string;
  kind: "decision" | "buy" | "settle" | "sell";
  /** Fill price for buy and sell markers; the close otherwise. */
  price?: number;
};

/** A price the user chose (their buy or sell price), drawn as a labelled line. */
export type Level = { price: number; label: string };

const W = 520;
const H = 280;
const PAD = { top: 14, right: 14, bottom: 14, left: 14 };

const MARKER_LABEL: Record<Marker["kind"], string> = {
  decision: "event.marker_decision",
  buy: "event.marker_buy",
  settle: "event.marker_settle",
  sell: "event.marker_sell",
};

const signed = (value: number) =>
  `${value > 0 ? "+" : ""}${formatPct(Math.round(value * 10) / 10)}%`;

/**
 * Prices of a real event (F10 screen).
 * - `line`: closes, for the view before the decision; `next` adds the order
 *   session's floor–ceiling band beside it (known before that session opens).
 * - `ohlc`: one bar per session for the result, hollow when the close is at or
 *   above the open, filled when below (never green or red).
 * No price axis or gridlines that could read as levels or targets: values are
 * read per session on hover, tap or arrow keys, and in the table below.
 * The caller passes only the sessions it may show.
 */
export function PriceChart({
  sessions,
  ticker,
  mode = "line",
  markers = [],
  levels = [],
  next,
  index,
}: {
  sessions: Session[];
  ticker: string;
  mode?: "line" | "ohlc";
  markers?: Marker[];
  levels?: Level[];
  next?: Session;
  /** Market index closes and the date to rebase them on (the decision session). */
  index?: {
    name: string;
    closes: { date: string; close: number }[];
    base: string;
  };
}) {
  const id = useId();
  const [active, setActive] = useState<number | null>(null);
  if (sessions.length < 2) return null;

  // Index rebased so it starts at the stock's close on the base session.
  const baseSession = sessions.find((s) => s.date === index?.base);
  const baseIndex = index?.closes.find((c) => c.date === index.base);
  const indexAt = (date: string): number | null => {
    if (!index || !baseSession || !baseIndex) return null;
    const close = index.closes.find((c) => c.date === date)?.close;
    return close === undefined
      ? null
      : (close / baseIndex.close) * baseSession.close;
  };
  const indexPct = (date: string): number | null => {
    const close = index?.closes.find((c) => c.date === date)?.close;
    return close === undefined || !baseIndex
      ? null
      : ((close - baseIndex.close) / baseIndex.close) * 100;
  };

  const slots = sessions.length + (next ? 1 : 0);
  const values = [
    ...sessions.flatMap((s) => (mode === "ohlc" ? [s.high, s.low] : [s.close])),
    ...levels.map((l) => l.price),
    ...(next ? [next.ceiling, next.floor] : []),
    ...sessions
      .map((s) => indexAt(s.date))
      .filter((v): v is number => v !== null),
  ];
  const low = Math.min(...values);
  const high = Math.max(...values);
  const span = high - low || 1;
  const step = (W - PAD.left - PAD.right) / slots;
  const x = (i: number) => PAD.left + step * (i + 0.5);
  const y = (v: number) =>
    PAD.top + ((high - v) * (H - PAD.top - PAD.bottom)) / span;
  const at = (date: string) => sessions.findIndex((s) => s.date === date);
  const shown = markers.filter((m) => at(m.date) >= 0);

  const closeLine = sessions.map((s, i) => `${x(i)},${y(s.close)}`).join(" ");
  const area = `${x(0)},${H - PAD.bottom} ${closeLine} ${x(sessions.length - 1)},${H - PAD.bottom}`;
  const indexLine = sessions
    .map((s, i) => {
      const v = indexAt(s.date);
      return v === null ? null : `${x(i)},${y(v)}`;
    })
    .filter(Boolean)
    .join(" ");

  // About five dates on the time axis, always the first and the last.
  const tickCount = Math.min(5, sessions.length);
  const dateTicks = [
    ...new Set(
      Array.from({ length: tickCount }, (_, k) =>
        Math.round((k * (sessions.length - 1)) / (tickCount - 1)),
      ),
    ),
  ];

  const pick = (event: PointerEvent<HTMLDivElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * W;
    const i = Math.floor((px - PAD.left) / step);
    setActive(Math.max(0, Math.min(sessions.length - 1, i)));
  };
  const keys = (event: KeyboardEvent<HTMLDivElement>) => {
    const last = sessions.length - 1;
    const move: Record<string, number> = {
      ArrowLeft: (active ?? last + 1) - 1,
      ArrowRight: (active ?? -1) + 1,
      Home: 0,
      End: last,
    };
    if (!(event.key in move)) return;
    event.preventDefault();
    setActive(Math.max(0, Math.min(last, move[event.key])));
  };

  const a = active === null ? null : sessions[active];
  const prev = active ? sessions[active - 1] : null;
  const left = (px: number) => `${(px / W) * 100}%`;
  const top = (py: number) => `${(py / H) * 100}%`;

  return (
    <figure>
      {/* Values of the session under the pointer or keyboard focus. */}
      <div
        role="status"
        className="mb-2 flex min-h-12 flex-wrap items-center gap-x-3 gap-y-0.5 rounded-control bg-sunken px-3 py-1.5 text-sm tabular-nums"
      >
        {a ? (
          <>
            <span className="font-semibold">{formatDate(a.date)}</span>
            {mode === "ohlc" &&
              (["open", "high", "low"] as const).map((k) => (
                <Value
                  key={k}
                  label={t(`chart.${k}`)}
                  value={formatVnd(a[k])}
                />
              ))}
            <Value label={t("chart.close")} value={formatVnd(a.close)} />
            {prev && (
              <Value
                label={t("chart.change")}
                value={signed(((a.close - prev.close) / prev.close) * 100)}
              />
            )}
            {index && indexPct(a.date) !== null && (
              <span className="text-muted-foreground">
                {t("chart.index_change", {
                  index: index.name,
                  pct: signed(indexPct(a.date)!),
                })}
              </span>
            )}
          </>
        ) : (
          <span id={`${id}-hint`} className="text-muted-foreground">
            {t("chart.hint")}
          </span>
        )}
      </div>
      <div
        tabIndex={0}
        role="group"
        aria-label={t("chart.group", { ticker })}
        aria-describedby={`${id}-hint`}
        onPointerMove={pick}
        onPointerDown={pick}
        onPointerLeave={(e) => e.pointerType === "mouse" && setActive(null)}
        onKeyDown={keys}
        onBlur={() => setActive(null)}
        className="relative touch-pan-y rounded-control focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring"
      >
        <svg
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-label={t("event.chart_label", {
            ticker,
            from: formatDate(sessions[0].date),
            to: formatDate(sessions[sessions.length - 1].date),
            low: formatVnd(Math.min(...sessions.map((s) => s.low))),
            high: formatVnd(Math.max(...sessions.map((s) => s.high))),
          })}
          className="block h-auto w-full"
        >
          {next && (
            <rect
              x={x(sessions.length) - step * 0.4}
              y={y(next.ceiling)}
              width={step * 0.8}
              height={y(next.floor) - y(next.ceiling)}
              rx={4}
              className="fill-pop-yellow/50 stroke-foreground/30"
            />
          )}
          {shown
            .filter((m) => m.kind === "decision" || m.kind === "settle")
            .map((m) => (
              <line
                key={m.kind}
                x1={x(at(m.date))}
                x2={x(at(m.date))}
                y1={PAD.top}
                y2={H - PAD.bottom}
                className={
                  m.kind === "decision"
                    ? "stroke-foreground/40"
                    : "stroke-accent/60"
                }
                strokeDasharray="4 4"
                strokeWidth={1.5}
              />
            ))}
          {levels.map((level) => (
            <line
              key={level.label}
              x1={PAD.left}
              x2={W - PAD.right}
              y1={y(level.price)}
              y2={y(level.price)}
              className="stroke-foreground/50"
              strokeDasharray="2 4"
              strokeWidth={1.5}
            />
          ))}
          {indexLine && (
            <polyline
              points={indexLine}
              fill="none"
              className="stroke-pop-coral"
              strokeWidth={2}
              strokeDasharray="6 3"
            />
          )}
          {mode === "line" ? (
            <>
              <polygon points={area} className="fill-accent/10" />
              <polyline
                points={closeLine}
                fill="none"
                className="stroke-accent"
                strokeWidth={2.5}
                strokeLinejoin="round"
                strokeLinecap="round"
              />
            </>
          ) : (
            sessions.map((s, i) => {
              const up = s.close >= s.open;
              const top = y(Math.max(s.open, s.close));
              const body = Math.max(1.5, Math.abs(y(s.open) - y(s.close)));
              const w = Math.max(3, step * 0.55);
              return (
                <g key={s.date} className="stroke-foreground">
                  <line
                    x1={x(i)}
                    x2={x(i)}
                    y1={y(s.high)}
                    y2={y(s.low)}
                    strokeWidth={1.5}
                  />
                  <rect
                    x={x(i) - w / 2}
                    y={top}
                    width={w}
                    height={body}
                    strokeWidth={1.5}
                    className={up ? "fill-surface" : "fill-foreground"}
                  />
                </g>
              );
            })
          )}
          {shown
            .filter((m) => m.kind === "buy" || m.kind === "sell")
            .map((m) => {
              const i = at(m.date);
              const price = m.price ?? sessions[i].close;
              return m.kind === "buy" ? (
                <circle
                  key={m.kind}
                  cx={x(i)}
                  cy={y(price)}
                  r={7}
                  className="fill-accent stroke-surface"
                  strokeWidth={2.5}
                />
              ) : (
                <rect
                  key={m.kind}
                  x={x(i) - 7}
                  y={y(price) - 7}
                  width={14}
                  height={14}
                  className="fill-accent stroke-surface"
                  strokeWidth={2.5}
                />
              );
            })}
          {active !== null && (
            <line
              x1={x(active)}
              x2={x(active)}
              y1={PAD.top}
              y2={H - PAD.bottom}
              className="stroke-foreground/60"
              strokeWidth={1}
            />
          )}
        </svg>

        {/* Labels in HTML so they stay readable at any width. */}
        {levels.map((level) => (
          <span
            key={level.label}
            aria-hidden
            style={{ top: top(y(level.price)), left: 0 }}
            className="pointer-events-none absolute -translate-y-full rounded bg-surface/90 px-1 text-xs font-medium tabular-nums"
          >
            {level.label}
          </span>
        ))}
      </div>

      <div className="relative mt-1 h-5 text-xs text-muted-foreground tabular-nums">
        {dateTicks.map((i, k) => {
          const last = k === dateTicks.length - 1;
          // Middle dates too close to the full dates at either end would overlap.
          const pos = x(i) / W;
          if (k !== 0 && !last && (pos < 0.22 || pos > 0.75)) return null;
          return (
            <span
              key={i}
              style={
                k === 0
                  ? { left: 0 }
                  : last
                    ? { right: next ? left(step) : 0 }
                    : { left: left(x(i)) }
              }
              className={cn(
                "absolute whitespace-nowrap",
                k !== 0 && !last && "hidden -translate-x-1/2 sm:inline",
              )}
            >
              {k === 0 || last
                ? formatDate(sessions[i].date)
                : formatDate(sessions[i].date).slice(0, 5)}
            </span>
          );
        })}
      </div>

      <figcaption className="mt-3 space-y-1.5 text-sm text-muted-foreground">
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {shown.map((m) => (
            <span key={m.kind} className="inline-flex items-center gap-1.5">
              <MarkerKey kind={m.kind} />
              {t(MARKER_LABEL[m.kind])} {formatDate(m.date)}
            </span>
          ))}
          {next && (
            <span className="inline-flex items-center gap-1.5">
              <span
                aria-hidden
                className="size-3 rounded-sm border border-foreground/30 bg-pop-yellow/50"
              />
              {t("chart.band", {
                date: formatDate(next.date),
                floor: formatVnd(next.floor),
                ceiling: formatVnd(next.ceiling),
              })}
            </span>
          )}
          {indexLine && index && (
            <span className="inline-flex items-center gap-1.5">
              <span
                aria-hidden
                className="w-4 border-t-2 border-dashed border-pop-coral"
              />
              {t("chart.index_line", { index: index.name })}
            </span>
          )}
        </div>
        {mode === "ohlc" && <p>{t("chart.candle_key")}</p>}
      </figcaption>

      <details className="mt-3 text-sm">
        <summary className="inline-flex min-h-11 cursor-pointer items-center font-medium text-accent">
          {t("chart.table")}
        </summary>
        <div className="max-h-72 overflow-auto rounded-control border border-border">
          <table className="w-full text-right tabular-nums">
            <thead className="sticky top-0 bg-sunken">
              <tr>
                <th scope="col" className="px-3 py-2 text-left">
                  {t("chart.th_date")}
                </th>
                {mode === "ohlc" &&
                  (["open", "high", "low"] as const).map((k) => (
                    <th key={k} scope="col" className="px-3 py-2">
                      {t(`chart.${k}`)}
                    </th>
                  ))}
                <th scope="col" className="px-3 py-2">
                  {t("chart.close")}
                </th>
                {index && (
                  <th scope="col" className="px-3 py-2">
                    {t("chart.th_index", { index: index.name })}
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr key={s.date} className="border-t border-border">
                  <th scope="row" className="px-3 py-1.5 text-left font-normal">
                    {formatDate(s.date)}
                  </th>
                  {mode === "ohlc" &&
                    (["open", "high", "low"] as const).map((k) => (
                      <td key={k} className="px-3 py-1.5">
                        {formatVnd(s[k])}
                      </td>
                    ))}
                  <td className="px-3 py-1.5">{formatVnd(s.close)}</td>
                  {index && (
                    <td className="px-3 py-1.5">
                      {index.closes
                        .find((c) => c.date === s.date)
                        ?.close.toLocaleString("vi-VN") ?? ""}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}

function Value({ label, value }: { label: string; value: string }) {
  return (
    <span>
      <span className="text-muted-foreground">{label} </span>
      <span className="font-medium">{value}</span>
    </span>
  );
}

function MarkerKey({ kind }: { kind: Marker["kind"] }) {
  if (kind === "buy")
    return <span aria-hidden className="size-3 rounded-full bg-accent" />;
  if (kind === "sell") return <span aria-hidden className="size-3 bg-accent" />;
  return (
    <span
      aria-hidden
      className={cn(
        "h-3 border-l-2 border-dashed",
        kind === "decision" ? "border-foreground/40" : "border-accent/60",
      )}
    />
  );
}
