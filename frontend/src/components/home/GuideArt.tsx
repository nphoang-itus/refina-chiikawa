import type { ReactNode } from "react";
import {
  BookOpen,
  Check,
  Quote,
  Hand,
  Hourglass,
  Coins,
  Lock,
  Search,
  Sparkles,
} from "lucide-react";
import { VerdictBadge } from "@/components/Evidence";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";

/*
 * Guide illustrations, drawn with the app's own tokens so they always match
 * the real screens. Decorative only: every caller marks them aria-hidden.
 */

function Bar({ className }: { className?: string }) {
  return (
    <span
      className={cn("block h-2 rounded-full bg-border-strong", className)}
    />
  );
}

/** A white "screen" floating on the coloured panel. */
export function Frame({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "w-full max-w-sm rounded-[1.5rem] bg-surface p-5 text-left shadow-float",
        className,
      )}
    >
      {children}
    </div>
  );
}

/** The path: lessons in order, one marked as the suggestion, mastery chips. */
function PathArt() {
  return (
    <Frame className="space-y-2">
      <Bar className="mb-3 h-3 w-1/2 bg-foreground/80" />
      {[0, 1, 2].map((i) => (
        <div
          key={i}
          className={cn(
            "flex items-center gap-3 rounded-2xl border p-3",
            i === 1 ? "border-accent ring-2 ring-accent" : "border-border",
          )}
        >
          <span
            className={cn(
              "grid size-8 shrink-0 place-items-center rounded-full text-sm font-semibold",
              i === 0 ? "bg-accent text-accent-foreground" : "bg-sunken",
            )}
          >
            {i === 0 ? <Check className="size-4" /> : i + 1}
          </span>
          <div className="flex-1 space-y-1.5">
            <Bar className="w-1/3 bg-muted-foreground/40" />
            <Bar className="w-5/6 bg-foreground/70" />
          </div>
        </div>
      ))}
      <div className="flex flex-wrap gap-1.5 pt-2">
        {(["understood", "learning", "new"] as const).map((level) => (
          <span
            key={level}
            className="rounded-full bg-sunken px-2.5 py-1 text-xs font-medium"
          >
            {t(`mastery.${level}`)}
          </span>
        ))}
      </div>
    </Frame>
  );
}

/** A lesson's sections and a quiz question graded with its explanation. */
function LessonArt() {
  return (
    <Frame>
      <p className="flex items-center gap-1.5 text-sm font-semibold">
        <BookOpen className="size-4" />
        {t("guide.art_lesson")}
      </p>
      <div className="mt-2 space-y-1.5">
        <Bar className="w-full" />
        <Bar className="w-4/5" />
      </div>
      <div className="mt-4 rounded-2xl border border-border p-3">
        <Bar className="w-3/4 bg-foreground/70" />
        <div className="mt-3 space-y-1.5">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className={cn(
                "flex items-center gap-2 rounded-xl border px-3 py-2",
                i === 1 ? "border-accent bg-accent-soft" : "border-border",
              )}
            >
              <span
                className={cn(
                  "size-3.5 shrink-0 rounded-full border-2",
                  i === 1 ? "border-accent bg-accent" : "border-border-strong",
                )}
              />
              <Bar className={i === 1 ? "w-2/3 bg-accent/40" : "w-1/2"} />
            </div>
          ))}
        </div>
        <p className="mt-3 flex items-center gap-1.5 text-sm font-semibold text-accent-strong">
          <Check className="size-4" />
          {t("quiz.correct")}
        </p>
        <Bar className="mt-1.5 w-5/6" />
      </div>
    </Frame>
  );
}

/** A real event: a cited sentence, its source chip and a candle chart. */
function EventArt() {
  const candles = [
    [40, 55, 45, 52],
    [48, 60, 50, 58],
    [52, 58, 54, 50],
    [46, 52, 48, 47],
    [44, 66, 48, 64],
    [60, 74, 63, 72],
    [68, 76, 72, 70],
  ];
  return (
    <Frame>
      <div className="space-y-1.5">
        <Bar className="w-full bg-foreground/70" />
        <Bar className="w-3/4 bg-foreground/70" />
      </div>
      <span className="mt-3 inline-flex items-center gap-1.5 rounded-full border border-accent bg-accent-soft px-3 py-1 text-xs font-medium text-accent-strong">
        <Quote className="size-3.5" />
        {t("guide.art_source")}
      </span>
      <svg viewBox="0 0 140 64" className="mt-4 h-36 w-full">
        {candles.map(([low, high, open, close], i) => {
          const x = 10 + i * 19;
          const y = (v: number) => 62 - (v - 38) * 1.5;
          const up = close >= open;
          return (
            <g key={i}>
              <line
                x1={x}
                x2={x}
                y1={y(high)}
                y2={y(low)}
                className="stroke-foreground"
                strokeWidth={1.2}
              />
              <rect
                x={x - 4}
                width={8}
                y={y(Math.max(open, close))}
                height={Math.max(Math.abs(close - open) * 1.5, 1.5)}
                className={
                  up ? "fill-surface stroke-foreground" : "fill-foreground"
                }
                strokeWidth={1.2}
              />
            </g>
          );
        })}
        <line
          x1={4}
          x2={136}
          y1={35}
          y2={35}
          className="stroke-accent"
          strokeDasharray="3 3"
          strokeWidth={1}
        />
      </svg>
    </Frame>
  );
}

function DecideArt() {
  const choices = [
    { key: "wait", icon: <Hourglass /> },
    { key: "decline", icon: <Hand /> },
    { key: "allocate", icon: <Coins /> },
  ];
  return (
    <Frame>
      <p className="text-sm font-semibold">{t("practice.budget_title")}</p>
      <div className="mt-2 flex gap-1.5">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className={cn(
              "inline-flex h-7 w-16 items-center justify-center rounded-full border",
              i === 1 ? "border-accent bg-accent-soft" : "border-border",
            )}
          >
            {i === 1 ? (
              <Check className="size-3.5 text-accent" />
            ) : (
              <Bar className="w-8" />
            )}
          </span>
        ))}
      </div>
      <p className="mt-4 text-sm font-semibold">{t("practice.choice_title")}</p>
      <div className="mt-2 space-y-1.5">
        {choices.map(({ key, icon }) => (
          <div
            key={key}
            className={cn(
              "flex items-center gap-2 rounded-xl border px-3 py-2 text-sm [&_svg]:size-4",
              key === "allocate"
                ? "border-accent ring-1 ring-accent"
                : "border-border",
            )}
          >
            {icon}
            <span className="flex-1">{t(`practice.choice_${key}`)}</span>
            <span
              className={cn(
                "size-3.5 rounded-full border-2",
                key === "allocate"
                  ? "border-accent bg-accent"
                  : "border-border-strong",
              )}
            />
          </div>
        ))}
      </div>
    </Frame>
  );
}

function OutcomesArt() {
  return (
    <Frame>
      {/* Two identical outcome cards: no colour or order emphasis. */}
      <div className="grid grid-cols-2 gap-2 rounded-2xl bg-accent-soft p-2">
        {[0, 1].map((i) => (
          <div key={i} className="space-y-2 rounded-xl bg-surface p-3">
            <Bar className="w-3/4 bg-foreground/60" />
            <Bar className="h-4 w-full bg-foreground/80" />
            <Bar className="w-1/2" />
          </div>
        ))}
      </div>
      <div className="mt-3 rounded-2xl bg-tint-butter p-3">
        <p className="flex items-center gap-1.5 text-sm font-semibold">
          <Sparkles className="size-4" />
          {t("practice.reflection_title")}
        </p>
        <div className="mt-2 space-y-1.5">
          <Bar className="w-full bg-foreground/25" />
          <Bar className="w-4/5 bg-foreground/25" />
        </div>
      </div>
    </Frame>
  );
}

function PasteArt() {
  return (
    <Frame>
      <p className="text-sm font-semibold">{t("check.label")}</p>
      <div className="mt-2 space-y-2 rounded-2xl border border-border-strong p-3">
        <Bar className="w-full" />
        <Bar className="w-11/12" />
        <Bar className="w-3/4" />
        <Bar className="w-1/2" />
      </div>
      <div className="mt-3 flex items-center justify-between">
        <Bar className="w-12" />
        <span className="inline-flex items-center gap-1.5 rounded-full bg-accent px-4 py-2 text-sm font-medium text-accent-foreground">
          <Search className="size-4" />
          {t("check.submit")}
        </span>
      </div>
    </Frame>
  );
}

function ConsentArt() {
  return (
    <Frame>
      <span className="mx-auto mb-3 block h-1 w-10 rounded-full bg-border-strong" />
      <p className="font-semibold">{t("consent.title")}</p>
      <div className="mt-2 space-y-1.5">
        <Bar className="w-full" />
        <Bar className="w-5/6" />
        <Bar className="w-2/3" />
      </div>
      <p className="mt-3 flex items-center gap-1.5 text-xs text-muted-foreground">
        <Lock className="size-3.5" />
        <Bar className="w-32" />
      </p>
      {/* Equal weight: same size and style for both answers. */}
      <div className="mt-4 grid grid-cols-2 gap-2 text-center text-xs font-medium">
        <span className="rounded-full border border-border-strong px-2 py-2">
          {t("consent.decline")}
        </span>
        <span className="rounded-full border border-border-strong px-2 py-2">
          {t("consent.accept")}
        </span>
      </div>
    </Frame>
  );
}

function ProgressArt() {
  const stages = ["analysing", "searching", "reading", "preparing"];
  return (
    <Frame>
      <p className="font-semibold">{t("check.waiting_title")}</p>
      <ol className="mt-3 space-y-3">
        {stages.map((stage, index) => {
          const state = index < 2 ? "done" : index === 2 ? "active" : "waiting";
          return (
            <li key={stage} className="flex items-center gap-3 text-sm">
              <span
                className={cn(
                  "grid size-7 shrink-0 place-items-center rounded-full border-2 text-xs font-semibold",
                  state === "done" && "border-accent bg-accent text-white",
                  state === "active" &&
                    "border-accent text-accent ring-4 ring-accent-soft",
                  state === "waiting" &&
                    "border-border-strong text-muted-foreground",
                )}
              >
                {state === "done" ? <Check className="size-3.5" /> : index + 1}
              </span>
              <span
                className={
                  state === "waiting" ? "text-muted-foreground" : "font-medium"
                }
              >
                {t(`stage.${stage}`)}
              </span>
            </li>
          );
        })}
      </ol>
    </Frame>
  );
}

function ReportArt() {
  return (
    <Frame className="space-y-3">
      {(["confirmed", "not_enough_evidence"] as const).map((verdict) => (
        <div key={verdict} className="rounded-2xl border border-border p-3">
          <div className="text-xs [&>span]:py-0.5 [&>span]:text-xs">
            <VerdictBadge verdict={verdict} />
          </div>
          <Bar className="mt-2.5 w-5/6 bg-foreground/70" />
          {verdict === "confirmed" && (
            <div className="mt-2.5 space-y-1.5 border-l-2 border-accent pl-3">
              <Bar className="w-full" />
              <Bar className="w-2/3" />
            </div>
          )}
        </div>
      ))}
    </Frame>
  );
}

export type GuideFlow = "practice" | "check";

export const GUIDE_ART: Record<GuideFlow, (() => ReactNode)[]> = {
  practice: [PathArt, DecideArt, OutcomesArt, LessonArt, EventArt],
  check: [PasteArt, ConsentArt, ProgressArt, ReportArt],
};

/** Panel colours per step: the bright illustration palette, in turn. */
export const GUIDE_TINTS = [
  "bg-pop-sky",
  "bg-pop-yellow",
  "bg-pop-coral",
  "bg-pop-lilac",
];
