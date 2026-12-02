import type { ReactNode } from "react";
import {
  Check,
  FileText,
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

function PickArt() {
  return (
    <Frame>
      <Bar className="h-3 w-1/2 bg-foreground/80" />
      <div className="mt-4 grid grid-cols-2 gap-3">
        {["bg-tint-peach", "bg-tint-sky"].map((tint, index) => (
          <div
            key={tint}
            className={cn(
              "rounded-2xl border border-border p-1.5",
              index === 0 && "ring-2 ring-accent",
            )}
          >
            <div
              className={cn(
                "flex h-16 items-end justify-end rounded-xl p-2 text-2xl font-display font-extrabold text-foreground/15",
                tint,
              )}
            >
              0{index + 1}
            </div>
            <div className="space-y-1.5 p-2">
              <Bar className="h-1.5 w-2/3 bg-accent-soft" />
              <Bar className="w-full" />
              <Bar className="w-3/4" />
            </div>
          </div>
        ))}
      </div>
    </Frame>
  );
}

function ReadArt() {
  return (
    <Frame className="space-y-3">
      {["w-full", "w-5/6"].map((w, i) => (
        <div key={i}>
          <Bar className="mb-1.5 h-1.5 w-1/3 bg-muted-foreground/40" />
          <div className="space-y-1.5 rounded-2xl rounded-tl-sm bg-sunken p-3">
            <Bar className={w} />
            <Bar className="w-2/3" />
          </div>
        </div>
      ))}
      <div className="flex items-center gap-3 rounded-2xl border border-border p-3">
        <span className="grid size-9 place-items-center rounded-xl bg-pop-yellow">
          <FileText className="size-4" />
        </span>
        <div className="flex-1 space-y-1.5">
          <Bar className="w-3/4 bg-foreground/70" />
          <Bar className="w-1/2" />
        </div>
      </div>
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
  practice: [PickArt, ReadArt, DecideArt, OutcomesArt],
  check: [PasteArt, ConsentArt, ProgressArt, ReportArt],
};

/** Panel colours per step: the bright illustration palette, in turn. */
export const GUIDE_TINTS = [
  "bg-pop-sky",
  "bg-pop-yellow",
  "bg-pop-coral",
  "bg-pop-lilac",
];
