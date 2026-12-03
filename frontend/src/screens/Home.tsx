import { useEffect, useState, type ReactNode } from "react";
import { ArrowDown, ArrowRight, Coins, Search, Wallet } from "lucide-react";
import { api } from "@/api/client";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/sheet";
import { Page } from "@/components/Page";
import { t } from "@/copy/t";
import { useMe } from "@/state/account";
import { href, type HomeSection } from "@/lib/router";
import { About } from "@/components/home/About";
import { Guide } from "@/components/home/Guide";
import { Help } from "@/components/home/Help";
import { Solution } from "@/components/home/Solution";
import { Peep } from "@/components/Peep";
import { clearPageState } from "@/state/session";

/** Practice art: a message, a coin and two identical outcome cards. */
function PracticeArt() {
  return (
    <span className="relative flex h-full flex-col justify-center gap-2 p-3">
      <span className="w-4/5 space-y-1.5 rounded-xl rounded-tl-sm bg-surface p-2 shadow-card">
        <span className="block h-1.5 w-11/12 rounded-full bg-border-strong" />
        <span className="block h-1.5 w-2/3 rounded-full bg-border-strong" />
      </span>
      <span className="grid grid-cols-2 gap-1.5">
        {[0, 1].map((i) => (
          <span key={i} className="space-y-1 rounded-lg bg-surface p-1.5">
            <span className="block h-1.5 w-1/2 rounded-full bg-pop-sky" />
            <span className="block h-1.5 w-5/6 rounded-full bg-foreground/70" />
          </span>
        ))}
      </span>
      <span className="absolute top-2 right-2 grid size-8 place-items-center rounded-full bg-pop-yellow shadow-card">
        <Coins className="size-4" />
      </span>
    </span>
  );
}

/** Check art: a message with one highlighted phrase and a lens. */
function CheckArt() {
  return (
    <span className="relative flex h-full items-center p-3">
      <span className="w-5/6 space-y-1.5 rounded-xl rounded-tl-sm bg-surface p-2.5 shadow-card">
        <span className="block h-1.5 w-full rounded-full bg-border-strong" />
        <span className="block h-1.5 w-3/4 rounded-full bg-pop-yellow" />
        <span className="block h-1.5 w-5/6 rounded-full bg-border-strong" />
        <span className="block h-1.5 w-1/2 rounded-full bg-pop-sky" />
      </span>
      <span className="absolute right-2 bottom-2 grid size-8 place-items-center rounded-full bg-accent text-accent-foreground shadow-card">
        <Search className="size-4" />
      </span>
    </span>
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
      className="group grid grid-cols-1 items-center gap-3 rounded-[1.75rem] border border-border bg-surface p-3 shadow-card hover:border-accent hover:shadow-float sm:grid-cols-[8.5rem_minmax(0,1fr)] sm:gap-5 motion-safe:transition"
    >
      <span
        aria-hidden
        className="hidden aspect-square overflow-hidden rounded-[1.25rem] bg-accent-soft sm:block"
      >
        {art}
      </span>
      <span className="flex min-w-0 flex-col px-2 py-1 sm:pl-0">
        <span className="text-xl font-display font-extrabold tracking-tight sm:text-2xl">
          {title}
        </span>
        <span className="mt-1 text-muted-foreground">{description}</span>
        <span className="mt-2 inline-flex items-center gap-2 self-start font-semibold text-accent sm:mt-3">
          {t("home.start")}
          <span className="grid size-8 place-items-center rounded-full bg-accent text-accent-foreground group-hover:translate-x-0.5 motion-safe:transition-transform">
            <ArrowRight aria-hidden className="size-4" />
          </span>
        </span>
      </span>
    </a>
  );
}

export function Home({
  notice,
  section,
}: {
  notice?: string | null;
  section?: HomeSection;
}) {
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

  const me = useMe();
  // `#/guide` and `#/help` open home at that section.
  useEffect(() => {
    if (section) document.getElementById(section)?.scrollIntoView();
  }, [section]);

  return (
    <Page
      back={false}
      width="full"
      flow={section}
      // Reset is for guests; a signed-in user signs out or deletes (F1, F8).
      footer={
        me?.signed_in ? undefined : (
          <button
            type="button"
            className="inline-flex min-h-10 cursor-pointer items-center text-foreground/80 transition-colors hover:text-accent"
            onClick={() => setConfirming(true)}
          >
            {t("session.reset")}
          </button>
        )
      }
    >
      <section className="mx-auto grid w-full max-w-6xl items-center gap-5 px-4 py-5 sm:gap-8 sm:px-6 sm:py-8 lg:min-h-[calc(100dvh-5rem)] lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)] lg:gap-16 lg:py-12">
        <div>
          <p className="inline-flex items-start gap-2 rounded-2xl bg-accent-soft px-4 py-1.5 text-sm font-medium text-accent-strong sm:items-center sm:rounded-full">
            <Wallet aria-hidden className="mt-0.5 size-4 shrink-0 sm:mt-0" />
            {t("home.virtual")}
          </p>
          <h1 className="mt-3 text-[2rem] leading-[1.08] font-display font-extrabold tracking-tight sm:text-5xl lg:mt-7 lg:text-[4.25rem]">
            {t("home.headline")}
          </h1>
          <p className="mt-3 max-w-xl text-muted-foreground sm:text-lg lg:mt-6 lg:text-xl">
            {t("home.purpose")}
          </p>
          <a
            href={href({ name: "home", section: "guide" })}
            className="mt-6 hidden min-h-11 items-center gap-2 font-semibold text-accent underline-offset-4 hover:underline lg:inline-flex"
          >
            {t("nav.guide")}
            <ArrowDown aria-hidden className="size-4" />
          </a>
          {message && (
            <div className="mt-6 max-w-xl">
              <Alert>{message}</Alert>
            </div>
          )}
        </div>
        <div className="relative lg:pt-28">
          {/* A reader peeking over the actions: decoration only. */}
          <span
            aria-hidden
            className="absolute top-0 right-10 hidden h-40 w-40 lg:block"
          >
            <span className="absolute inset-x-2 top-6 bottom-0 rounded-t-full bg-pop-yellow" />
            <Peep
              name="peep-64"
              className="relative h-full w-full object-contain object-bottom"
            />
          </span>
          <div className="relative rounded-[2.25rem] bg-sunken p-3 sm:p-4">
            <h2 className="px-2 pt-1 pb-3 font-semibold text-muted-foreground">
              {t("home.actions_title")}
            </h2>
            <div className="grid gap-3">
              <Action
                to={href({ name: "path" })}
                art={<PracticeArt />}
                title={t("home.practice")}
                description={t("home.practice_desc")}
              />
              <Action
                to={href({ name: "check" })}
                art={<CheckArt />}
                title={t("home.check")}
                description={t("home.check_desc")}
              />
            </div>
          </div>
        </div>
      </section>
      <About />
      <Guide />
      <Solution />
      <Help />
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
