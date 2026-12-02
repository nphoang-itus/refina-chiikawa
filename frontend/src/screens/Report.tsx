import { useState } from "react";
import type { Report, ReportClaim, Stage } from "@/api/reviews";
import { STAGES } from "@/api/reviews";
import { useAppConfig } from "@/api/config";
import { useReviewRun } from "@/api/useReviewRun";
import { EvidenceList, VerdictBadge, safeUrl } from "@/components/Evidence";
import { Page, Section } from "@/components/Page";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatVietnamTime } from "@/lib/format";
import { href, navigate } from "@/lib/router";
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
  if (config.error) {
    return (
      <Page title={t("check.failed_title")}>
        <Alert tone="warning">{config.error}</Alert>
      </Page>
    );
  }
  if (run.failure) {
    const expired = run.failure.status === 404;
    return (
      <Page title={t("check.failed_title")}>
        <Alert tone="warning">
          {expired ? t("check.expired") : run.failure.message}
        </Alert>
        <NewCheckLink />
      </Page>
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
      <Page title={t("check.failed_title")}>
        <Alert tone="warning">{t(key)}</Alert>
        <NewCheckLink />
      </Page>
    );
  }
  return (
    <ReportView report={state.report} onRecheck={() => setRecheck(true)} />
  );
}

function NewCheckLink() {
  return (
    <a
      href={href({ name: "check" })}
      className="mt-4 inline-flex min-h-11 items-center underline underline-offset-4"
    >
      {t("check.new_check")}
    </a>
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
  return (
    <Page title={t("check.waiting_title")}>
      <ol className="space-y-2" aria-live="polite">
        {STAGES.map((name, index) => {
          const status =
            index < current ? "done" : index === current ? "active" : "waiting";
          return (
            <li
              key={name}
              className={cn(
                "flex min-h-11 items-center justify-between rounded-md border px-4",
                status === "active"
                  ? "border-foreground font-semibold"
                  : "border-border",
              )}
            >
              <span>{t(`stage.${name}`)}</span>
              <span className="text-sm text-muted-foreground">
                {t(`stage.state_${status}`)}
              </span>
            </li>
          );
        })}
      </ol>
      <p className="mt-4 text-sm text-muted-foreground">
        {t("check.waiting_note")}
      </p>
      {stillRunning && (
        <div className="mt-4">
          <Alert tone="warning">
            <p>{t("check.still_running")}</p>
            <Button variant="outline" className="mt-2" onClick={onReload}>
              {t("check.reload")}
            </Button>
          </Alert>
        </div>
      )}
    </Page>
  );
}

function ClaimExplanation({ claim }: { claim: ReportClaim }) {
  const text =
    claim.explanation ??
    (claim.explanation_key ? t(claim.explanation_key) : null);
  return text ? <p className="mt-2">{text}</p> : null;
}

function CheckedClaim({ claim }: { claim: ReportClaim }) {
  return (
    <li className="rounded-lg border border-border p-4">
      {claim.verdict && <VerdictBadge verdict={claim.verdict} />}
      <p className="mt-2 font-medium">{claim.text}</p>
      <p className="mt-1 text-sm text-muted-foreground">
        {t("claim.original", { span: claim.original_span })}
      </p>
      <ClaimExplanation claim={claim} />
      {claim.leak_note_key ? (
        <p className="mt-2 text-sm">{t(claim.leak_note_key)}</p>
      ) : (
        claim.verdict === "not_enough_evidence" && (
          <p className="mt-2 text-sm">{t("claim.uncertainty")}</p>
        )
      )}
      <EvidenceList items={claim.evidence} />
    </li>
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

  return (
    <Page title={t("check.title")}>
      <p className="text-sm text-muted-foreground">
        {t(`source.${report.source_mode}`, { time })} ·{" "}
        {t(`status.${report.status}`)}
      </p>

      <Section title={t("coverage.title")}>
        <p>{t("check.scope")}</p>
        {report.status === "incomplete" && (
          <div className="mt-3">
            <Alert tone="warning">{t("check.incomplete")}</Alert>
          </div>
        )}
        <p className="mt-3">{t(`coverage.${report.coverage}`)}</p>
        {report.limitations.length > 0 && (
          <ul className="mt-2 list-disc space-y-1 pl-5">
            {report.limitations.map((limitation) => (
              <li key={limitation.code}>{t(limitation.detail_key)}</li>
            ))}
          </ul>
        )}
      </Section>

      <div className="mt-6 rounded-lg bg-muted p-4">
        <p>{t(report.summary.key, report.summary.counts)}</p>
      </div>

      {checked.length > 0 && (
        <Section title={t("claim.checked_title")}>
          <ul className="space-y-3">
            {checked.map((claim) => (
              <CheckedClaim key={claim.id} claim={claim} />
            ))}
          </ul>
        </Section>
      )}

      {report.consequence_question && (
        <div className="mt-4 rounded-lg border border-border p-4 font-medium">
          {t("leak.consequence_question")}
        </div>
      )}

      {unchecked.length > 0 && (
        <Section title={t("claim.unchecked_title")}>
          <ul className="space-y-2">
            {unchecked.map((claim) => (
              <li
                key={claim.id}
                className="rounded-lg border border-border p-3"
              >
                <p>{claim.text}</p>
                <p className="text-sm text-muted-foreground">
                  {t("claim.unchecked")}
                </p>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {opinions.length > 0 && (
        <Section title={t("claim.opinions_title")}>
          <ul className="space-y-2">
            {opinions.map((claim) => (
              <li
                key={claim.id}
                className="rounded-lg border border-border p-3"
              >
                <p className="text-sm text-muted-foreground">
                  {t(
                    claim.type === "forecast"
                      ? "claim.type_forecast"
                      : "claim.type_opinion",
                  )}
                </p>
                <p>{claim.text}</p>
                <p className="text-sm text-muted-foreground">
                  {t("claim.no_verdict")}
                </p>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <Section title={t("signal.section")}>
        {report.persuasion_signals.length === 0 ? (
          <p>{t("signal.none")}</p>
        ) : (
          <ul className="space-y-2">
            {report.persuasion_signals.map((signal, index) => (
              <li key={index} className="rounded-lg border border-border p-3">
                <p className="font-semibold">
                  {t(`signal.label_${signal.type}`)}
                </p>
                <p className="mt-1">
                  <mark className="rounded bg-highlight px-1">
                    {signal.span}
                  </mark>
                </p>
                <p className="mt-1">{t(signal.explanation_key)}</p>
              </li>
            ))}
          </ul>
        )}
        <p className="mt-2 text-sm text-muted-foreground">
          {t("signal.footer")}
        </p>
      </Section>

      <Section title={t("sources.title")}>
        {report.checked_sources.length === 0 ? (
          <p>{t("sources.none")}</p>
        ) : (
          <ul className="space-y-2">
            {report.checked_sources.map((source, index) => (
              <li key={index} className="rounded-md border border-border p-3">
                <p className="font-medium">{source.title}</p>
                <p className="text-sm text-muted-foreground">
                  {t(`authority.${source.authority}`)} ·{" "}
                  {t(source.read ? "sources.read" : "sources.not_read")}
                </p>
                {safeUrl(source.url) && (
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex min-h-11 items-center underline underline-offset-4"
                  >
                    {t("evidence.open_source")}
                  </a>
                )}
              </li>
            ))}
          </ul>
        )}
      </Section>

      <div className="mt-6 flex flex-col gap-2 sm:flex-row">
        <Button variant="outline" onClick={onRecheck}>
          {t("check.recheck")}
        </Button>
        <a
          href={href({ name: "practice", id: null })}
          className="inline-flex min-h-11 items-center justify-center rounded-md border border-border px-4"
        >
          {t("check.try_practice")}
        </a>
        <Button onClick={() => navigate({ name: "home" })}>
          {t("check.done")}
        </Button>
      </div>
    </Page>
  );
}
