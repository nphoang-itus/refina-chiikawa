import { useEffect, useState, type ReactNode } from "react";
import {
  Banknote,
  CircleAlert,
  Clock,
  EyeOff,
  Split,
  Hourglass,
  Info,
  KeyRound,
  Landmark,
  Lock,
  MessageCircleQuestion,
  MessageSquareQuote,
  Minus,
  ScanSearch,
  BadgePercent,
  Timer,
  type LucideIcon,
} from "lucide-react";
import type { Report, ReportClaim, Stage } from "@/api/reviews";
import { STAGES } from "@/api/reviews";
import { useAppConfig } from "@/api/config";
import { useReviewRun } from "@/api/useReviewRun";
import { EvidenceList, SourceLink, VerdictBadge } from "@/components/Evidence";
import { GlossaryText } from "@/components/Glossary";
import { Page, Section, StickyActions } from "@/components/Page";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { StateScreen } from "@/components/ui/state-screen";
import { VerticalStepper, type StepStatus } from "@/components/ui/stepper";
import { t } from "@/copy/t";
import { formatVietnamTime } from "@/lib/format";
import { href, navigate } from "@/lib/router";
import { summaryText } from "@/lib/summary";
import { Check } from "@/screens/Check";
import { getPastedText } from "@/state/session";

export function ReportScreen({ id }: { id: string }) {
  const config = useAppConfig();
  const run = useReviewRun(id, config.data?.client ?? null);
  const [recheck, setRecheck] = useState(false);

  if (recheck) {
    return (
      <Check
        recheckOf={id}
        notice={getPastedText() ? undefined : t("check.paste_again")}
      />
    );
  }
  if (config.error) return <Failure message={config.error} />;
  if (run.failure) {
    const expired = run.failure.status === 404;
    return (
      <Failure
        message={expired ? t("check.expired") : run.failure.message}
        icon={expired ? <Clock /> : undefined}
      />
    );
  }
  const state = run.state;
  if (!state || state.state === "running") {
    return (
      <Waiting
        stage={state?.state === "running" ? state.stage : null}
        stillRunning={run.stillRunning}
        onReload={run.reload}
      />
    );
  }
  if (state.state === "failed") {
    const code = state.error.code;
    const key =
      code === "out_of_scope_language" ||
      code === "interrupted" ||
      code === "busy"
        ? `check.${code}`
        : state.error.message_key;
    return (
      <Failure
        message={t(key)}
        icon={code === "busy" ? <Hourglass /> : undefined}
      />
    );
  }
  return (
    <ReportView report={state.report} onRecheck={() => setRecheck(true)} />
  );
}

/** Busy, failed or expired: a state screen, never shaped like a report (F3). */
function Failure({ message, icon }: { message: string; icon?: ReactNode }) {
  return (
    <Page flow="check">
      <StateScreen
        tone="warning"
        peep="peep-38"
        icon={icon ?? <CircleAlert />}
        title={t("check.failed_title")}
        actions={
          <>
            <ButtonLink href={href({ name: "check" })}>
              {t("check.new_check")}
            </ButtonLink>
            <ButtonLink variant="outline" href={href({ name: "home" })}>
              {t("common.back_home")}
            </ButtonLink>
          </>
        }
      >
        <p className="text-foreground">{message}</p>
      </StateScreen>
    </Page>
  );
}

/** Stages are marked only from the server's `stage`; nothing runs on a timer. */
export function Waiting({
  stage,
  stillRunning,
  onReload,
}: {
  stage: Stage | null;
  stillRunning: boolean;
  onReload: () => void;
}) {
  const current = stage ? STAGES.indexOf(stage) : -1;
  const steps = STAGES.map((name, index) => ({
    key: name,
    label: t(`stage.${name}`),
    status: (index < current
      ? "done"
      : index === current
        ? "active"
        : "waiting") as StepStatus,
  }));
  return (
    <Page flow="check">
      <StateScreen
        peep="peep-sitting-6"
        icon={<ScanSearch />}
        title={t("check.waiting_title")}
      />
      <div className="mx-auto max-w-md">
        <Card aria-live="polite">
          <VerticalStepper
            steps={steps}
            stateLabel={(status) => t(`stage.state_${status}`)}
          />
        </Card>
        <p className="mt-4 flex gap-2 text-sm text-muted-foreground">
          <Lock aria-hidden className="mt-0.5 size-4 shrink-0" />
          {t("check.waiting_note")}
        </p>
        {stillRunning && (
          <div className="mt-4">
            <Alert tone="warning">
              <p>{t("check.still_running")}</p>
              <Button variant="outline" className="mt-3" onClick={onReload}>
                {t("check.reload")}
              </Button>
            </Alert>
          </div>
        )}
      </div>
    </Page>
  );
}

const SIGNAL_ICON: Record<string, LucideIcon> = {
  exclusivity: KeyRound,
  secrecy: EyeOff,
  urgency: Timer,
  guarantee: BadgePercent,
  claimed_authority: Landmark,
  payment_request: Banknote,
};

function ClaimExplanation({ claim }: { claim: ReportClaim }) {
  const text =
    claim.explanation ??
    (claim.explanation_key ? t(claim.explanation_key) : null);
  return text ? (
    <p className="mt-3">
      <GlossaryText text={text} />
    </p>
  ) : null;
}

function Original({ span }: { span: string }) {
  return (
    <p className="mt-2 flex gap-2 text-sm text-muted-foreground">
      <MessageSquareQuote aria-hidden className="mt-0.5 size-4 shrink-0" />
      <span>{t("claim.original", { span })}</span>
    </p>
  );
}

function CheckedClaim({ claim }: { claim: ReportClaim }) {
  const note = claim.leak_note_key
    ? t(claim.leak_note_key)
    : claim.verdict === "not_enough_evidence"
      ? t("claim.uncertainty")
      : null;
  return (
    <li id={`claim-${claim.id}`}>
      <Card>
        {claim.verdict && <VerdictBadge verdict={claim.verdict} />}
        <h3 className="mt-3 text-lg font-semibold">
          <GlossaryText text={claim.text} />
        </h3>
        <Original span={claim.original_span} />
        <ClaimExplanation claim={claim} />
        {note && (
          <p className="mt-3 flex gap-2 rounded-control bg-sunken p-3 text-sm">
            <Info
              aria-hidden
              className="mt-0.5 size-4 shrink-0 text-muted-foreground"
            />
            <span>
              <GlossaryText text={note} />
            </span>
          </p>
        )}
        <EvidenceList items={claim.evidence} />
      </Card>
    </li>
  );
}

/** The section in the middle band of the viewport, for the section links. */
function useActiveSection(ids: string[]): string | null {
  const [active, setActive] = useState<string | null>(null);
  const key = ids.join(" ");
  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries)
          if (entry.isIntersecting) setActive(entry.target.id);
      },
      { rootMargin: "-30% 0px -60% 0px" },
    );
    for (const id of key.split(" ")) {
      const element = document.getElementById(id);
      if (element) observer.observe(element);
    }
    return () => observer.disconnect();
  }, [key]);
  return active;
}

function SectionNav({
  links,
  active,
}: {
  links: { id: string; label: string }[];
  active: string | null;
}) {
  return (
    <nav
      aria-label={t("report.sections")}
      className="sticky top-16 z-10 -mx-4 overflow-x-auto bg-background/95 px-4 py-2 backdrop-blur lg:static lg:mx-0 lg:mt-4 lg:bg-transparent lg:p-0"
    >
      <ul className="flex gap-2 lg:flex-col lg:gap-0">
        {links.map((link) => (
          <li key={link.id} className="shrink-0">
            <a
              href={`#${link.id}`}
              aria-current={active === link.id ? "location" : undefined}
              onClick={(event) => {
                // Hash routing: scroll to the section without changing the route.
                event.preventDefault();
                document.getElementById(link.id)?.scrollIntoView();
              }}
              className="inline-flex min-h-11 items-center rounded-full border border-border bg-surface px-4 text-sm font-medium hover:bg-sunken aria-[current]:border-accent aria-[current]:bg-accent-soft aria-[current]:text-accent-strong lg:w-full lg:rounded-control lg:border-0 lg:border-l-2 lg:border-transparent lg:bg-transparent lg:px-3 lg:text-base lg:aria-[current]:border-accent"
            >
              {link.label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export function ReportView({
  report,
  onRecheck,
}: {
  report: Report;
  onRecheck: () => void;
}) {
  const checked = report.claims.filter((c) => c.checked);
  const unchecked = report.claims.filter(
    (c) => !c.checked && c.type === "fact",
  );
  const opinions = report.claims.filter((c) => c.type !== "fact");
  const time = formatVietnamTime(report.checked_at);
  const incomplete = report.status === "incomplete";

  const links = [
    checked.length + unchecked.length > 0 && {
      id: "facts",
      label: t("report.nav_facts"),
    },
    opinions.length > 0 && { id: "opinions", label: t("report.nav_opinions") },
    { id: "signals", label: t("report.nav_signals") },
    { id: "coverage", label: t("report.nav_coverage") },
    { id: "sources", label: t("report.nav_sources") },
  ].filter((l): l is { id: string; label: string } => Boolean(l));
  const active = useActiveSection(links.map((l) => l.id));

  return (
    <Page width="wide" flow="check" glossary>
      <div className="lg:grid lg:grid-cols-[20rem_minmax(0,1fr)] lg:gap-10 xl:grid-cols-[22rem_minmax(0,1fr)]">
        {/* Summary column: sticky on desktop, first on phones. */}
        <aside className="lg:sticky lg:top-24 lg:self-start">
          <p className="flex items-center gap-1.5 text-sm text-muted-foreground">
            <Clock aria-hidden className="size-4" />
            {t(`source.${report.source_mode}`, { time })}
          </p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
            {t("report.title")}
          </h1>
          <div className="mt-3">
            <Badge tone={incomplete ? "warning" : "neutral"}>
              {t(`status.${report.status}`)}
            </Badge>
          </div>

          {incomplete && (
            <div className="mt-4">
              <Alert tone="warning" title={t("status.incomplete")}>
                <p>{t("check.incomplete")}</p>
              </Alert>
            </div>
          )}

          <Card className="mt-4">
            <h2 className="text-sm font-semibold tracking-wide text-muted-foreground uppercase">
              {t("report.summary_title")}
            </h2>
            <p className="mt-2">
              <GlossaryText text={summaryText(report.summary)} />
            </p>
            {checked.length > 0 && (
              <ul className="mt-3 space-y-2 border-t border-border pt-3">
                {checked.map((claim) => (
                  <li key={claim.id}>
                    <a
                      href={`#claim-${claim.id}`}
                      onClick={(event) => {
                        event.preventDefault();
                        document
                          .getElementById(`claim-${claim.id}`)
                          ?.scrollIntoView();
                      }}
                      className="-mx-2 flex min-h-11 flex-col gap-1 rounded-control px-2 py-2 hover:bg-sunken"
                    >
                      {claim.verdict && (
                        <VerdictBadge verdict={claim.verdict} />
                      )}
                      <span className="line-clamp-2 text-sm">{claim.text}</span>
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <div className="hidden lg:block">
            <SectionNav links={links} active={active} />
          </div>

          <StickyActions>
            <Button variant="outline" onClick={onRecheck}>
              {t("check.recheck")}
            </Button>
            <Button onClick={() => navigate({ name: "home" })}>
              {t("check.done")}
            </Button>
          </StickyActions>
        </aside>

        <div className="mt-6 lg:mt-0">
          <div className="lg:hidden">
            <SectionNav links={links} active={active} />
          </div>

          {checked.length > 0 && (
            <Section
              id="facts"
              title={t("claim.checked_title")}
              className="mt-4 lg:mt-0"
            >
              <ul className="space-y-4">
                {checked.map((claim) => (
                  <CheckedClaim key={claim.id} claim={claim} />
                ))}
              </ul>
            </Section>
          )}

          {report.consequence_question && (
            <Card tone="sunken" className="mt-4 flex items-start gap-3">
              <MessageCircleQuestion
                aria-hidden
                className="mt-0.5 size-5 shrink-0 text-accent"
              />
              <p className="font-medium">{t("leak.consequence_question")}</p>
            </Card>
          )}

          {unchecked.length > 0 && (
            <Section
              id={checked.length > 0 ? undefined : "facts"}
              title={t("claim.unchecked_title")}
            >
              <ul className="space-y-2">
                {unchecked.map((claim) => (
                  <li key={claim.id}>
                    <Card tone="outline" className="flex gap-3">
                      <Minus
                        aria-hidden
                        className="mt-1 size-4 shrink-0 text-muted-foreground"
                      />
                      <div>
                        <p className="font-medium">
                          <GlossaryText text={claim.text} />
                        </p>
                        <p className="mt-1 text-sm text-muted-foreground">
                          {t("claim.unchecked")}
                        </p>
                      </div>
                    </Card>
                  </li>
                ))}
              </ul>
            </Section>
          )}

          {opinions.length > 0 && (
            <Section id="opinions" title={t("claim.opinions_title")}>
              <ul className="space-y-2">
                {opinions.map((claim) => (
                  <li key={claim.id}>
                    <Card tone="outline">
                      <Badge>
                        {t(
                          claim.type === "forecast"
                            ? "claim.type_forecast"
                            : "claim.type_opinion",
                        )}
                      </Badge>
                      <p className="mt-2 font-medium">
                        <GlossaryText text={claim.text} />
                      </p>
                      <p className="mt-1 text-sm text-muted-foreground">
                        {t("claim.no_verdict")}
                      </p>
                    </Card>
                  </li>
                ))}
              </ul>
            </Section>
          )}

          <Section id="signals" title={t("signal.section")}>
            {report.persuasion_signals.length === 0 ? (
              <Card tone="outline">{t("signal.none")}</Card>
            ) : (
              <ul className="grid gap-3 xl:grid-cols-2">
                {report.persuasion_signals.map((signal, index) => {
                  const Icon = SIGNAL_ICON[signal.type] ?? Info;
                  return (
                    <li key={index}>
                      <Card className="h-full">
                        <p className="flex items-center gap-2 font-semibold">
                          <span
                            aria-hidden
                            className="grid size-8 shrink-0 place-items-center rounded-full bg-sunken"
                          >
                            <Icon className="size-4" />
                          </span>
                          {t(`signal.label_${signal.type}`)}
                        </p>
                        <p className="mt-3">
                          <mark className="rounded bg-highlight px-1 py-0.5 text-foreground">
                            {t("common.quote", { text: signal.span })}
                          </mark>
                        </p>
                        <p className="mt-2 text-muted-foreground">
                          <GlossaryText text={t(signal.explanation_key)} />
                        </p>
                      </Card>
                    </li>
                  );
                })}
              </ul>
            )}
            <p className="mt-3 text-muted-foreground">
              <GlossaryText text={t("signal.footer")} />
            </p>
          </Section>

          <Section id="coverage" title={t("coverage.title")}>
            <Card tone="outline">
              <p>
                <GlossaryText text={t("check.scope")} />
              </p>
              <p className="mt-3 font-medium">
                <GlossaryText text={t(`coverage.${report.coverage}`)} />
              </p>
              {report.limitations.length > 0 && (
                <ul className="mt-2 list-disc space-y-1 pl-5">
                  {report.limitations.map((limitation) => (
                    <li key={limitation.code}>
                      <GlossaryText text={t(limitation.detail_key)} />
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </Section>

          <Section id="sources" title={t("sources.title")}>
            {report.checked_sources.length === 0 ? (
              <Card tone="outline">{t("sources.none")}</Card>
            ) : (
              <ul className="space-y-2">
                {report.checked_sources.map((source, index) => (
                  <li key={index}>
                    <Card tone="outline">
                      <div className="flex flex-wrap gap-1.5">
                        <Badge>{t(`authority.${source.authority}`)}</Badge>
                        <Badge tone={source.read ? "neutral" : "warning"}>
                          {t(source.read ? "sources.read" : "sources.not_read")}
                        </Badge>
                      </div>
                      <p className="mt-2 font-medium">
                        <GlossaryText text={source.title} />
                      </p>
                      <SourceLink url={source.url} />
                    </Card>
                  </li>
                ))}
              </ul>
            )}
          </Section>

          <div className="mt-8">
            <ButtonLink variant="outline" href={href({ name: "path" })}>
              <Split aria-hidden />
              {t("check.try_practice")}
            </ButtonLink>
          </div>
        </div>
      </div>
    </Page>
  );
}
