import { useState, type ReactNode } from "react";
import { ArrowUpRight, Search, Wallet } from "lucide-react";
import { api } from "@/api/client";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/sheet";
import { Page } from "@/components/Page";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { href } from "@/lib/router";
import { clearPageState } from "@/state/session";

const bar = "h-2 rounded-full bg-border-strong/70";

/** Practice art: a message, then two identical outcome cards (no emphasis). */
function PracticeArt() {
  return (
    <div className="flex h-full flex-col justify-center gap-3 p-5">
      <div className="w-3/4 space-y-2 rounded-2xl rounded-tl-sm bg-surface p-3 shadow-card">
        <div className={cn(bar, "w-11/12")} />
        <div className={cn(bar, "w-2/3")} />
      </div>
      <div className="grid grid-cols-2 gap-3">
        {[0, 1].map((i) => (
          <div
            key={i}
            className="space-y-2 rounded-2xl bg-surface p-3 shadow-card"
          >
            <div className="h-2 w-1/2 rounded-full bg-tint-lavender" />
            <div className={cn(bar, "w-5/6")} />
          </div>
        ))}
      </div>
    </div>
  );
}

/** Check art: a message with one highlighted phrase and a lens. */
function CheckArt() {
  return (
    <div className="relative flex h-full items-center p-5">
      <div className="w-5/6 space-y-2 rounded-2xl rounded-tl-sm bg-surface p-4 shadow-card">
        <div className={cn(bar, "w-full")} />
        <div className="h-2 w-3/4 rounded-full bg-highlight" />
        <div className={cn(bar, "w-5/6")} />
        <div className={cn(bar, "w-1/2")} />
      </div>
      <span className="absolute right-5 bottom-5 grid size-12 place-items-center rounded-full bg-accent text-accent-foreground shadow-float">
        <Search className="size-5" />
      </span>
    </div>
  );
}

/** Both actions share this one element and style: neither is primary (F1). */
function Action({
  to,
  art,
  title,
  description,
}: {
  to: string;
  art: ReactNode;
  title: string;
  description: string;
}) {
  return (
    <a
      href={to}
      data-home-action
      className="group flex h-full flex-col rounded-[2rem] bg-surface p-2.5 shadow-float"
    >
      <span
        aria-hidden
        className="block aspect-[16/9] overflow-hidden rounded-[1.5rem] bg-tint-lavender"
      >
        {art}
      </span>
      <span className="flex flex-1 flex-col p-4 pt-5">
        <span className="text-2xl font-semibold tracking-tight">{title}</span>
        <span className="mt-1.5 flex-1 text-muted-foreground">
          {description}
        </span>
        <span className="mt-5 inline-flex items-center gap-2 self-start rounded-full bg-sunken py-1 pr-1 pl-4 font-medium group-hover:bg-accent group-hover:text-accent-foreground motion-safe:transition-colors">
          {t("home.start")}
          <span className="grid size-9 place-items-center rounded-full bg-surface text-foreground">
            <ArrowUpRight aria-hidden className="size-4" />
          </span>
        </span>
      </span>
    </a>
  );
}

export function Home({ notice }: { notice?: string | null }) {
  const [confirming, setConfirming] = useState(false);
  const [message, setMessage] = useState<string | null>(notice ?? null);

  const reset = async () => {
    setConfirming(false);
    try {
      await api.resetSession();
      clearPageState();
      setMessage(t("session.reset_done"));
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : t("error.request_failed"),
      );
    }
  };

  // Symmetric fan on desktop: same size, same tilt magnitude, same colours.
  const tilt =
    "motion-safe:transition-transform motion-safe:duration-300 lg:hover:rotate-0 lg:hover:-translate-y-2 lg:focus-within:rotate-0";

  return (
    <Page
      back={false}
      width="wide"
      footer={
        <Button
          variant="link"
          className="text-muted-foreground"
          onClick={() => setConfirming(true)}
        >
          {t("session.reset")}
        </Button>
      }
    >
      <div className="text-center lg:pt-8">
        <p className="inline-flex items-start gap-2 rounded-2xl bg-surface/70 px-4 py-1.5 text-left text-sm font-medium text-muted-foreground shadow-card backdrop-blur sm:items-center sm:rounded-full">
          <Wallet aria-hidden className="mt-0.5 size-4 shrink-0 sm:mt-0" />
          {t("home.virtual")}
        </p>
        <h1 className="mt-6 text-5xl font-semibold tracking-tight sm:text-6xl lg:text-7xl">
          {t("home.title")}
        </h1>
        <p className="mx-auto mt-4 max-w-xl text-lg text-muted-foreground">
          {t("home.purpose")}
        </p>
      </div>
      {message && (
        <div className="mx-auto mt-6 max-w-xl">
          <Alert>{message}</Alert>
        </div>
      )}
      <div className="mx-auto mt-10 grid max-w-4xl grid-cols-1 gap-5 sm:grid-cols-2 lg:mt-14 lg:gap-8">
        <div className={cn(tilt, "lg:-rotate-2")}>
          <Action
            to={href({ name: "practice", id: null })}
            art={<PracticeArt />}
            title={t("home.practice")}
            description={t("home.practice_desc")}
          />
        </div>
        <div className={cn(tilt, "lg:rotate-2")}>
          <Action
            to={href({ name: "check" })}
            art={<CheckArt />}
            title={t("home.check")}
            description={t("home.check_desc")}
          />
        </div>
      </div>
      <Sheet
        open={confirming}
        title={t("session.reset")}
        onClose={() => setConfirming(false)}
      >
        <p>{t("session.reset_confirm")}</p>
        <div className="mt-6 flex flex-col gap-2 sm:flex-row-reverse">
          <Button variant="danger" onClick={() => void reset()}>
            {t("session.reset_yes")}
          </Button>
          <Button variant="outline" onClick={() => setConfirming(false)}>
            {t("session.reset_no")}
          </Button>
        </div>
      </Sheet>
    </Page>
  );
}
