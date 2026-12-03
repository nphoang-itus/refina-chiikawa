import { useState } from "react";
import { ApiFailure, api } from "@/api/client";
import { useAppConfig } from "@/api/config";
import { ConsentSheet } from "@/components/ConsentSheet";
import { GlossaryText } from "@/components/Glossary";
import { Lock, Search } from "lucide-react";
import { STAGES } from "@/api/reviews";
import { Page, StickyActions } from "@/components/Page";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { t } from "@/copy/t";
import { charCount, textProblem } from "@/lib/text";
import { navigate } from "@/lib/router";
import {
  getConsent,
  getPastedText,
  setPastedText,
  useConsent,
} from "@/state/session";

/** F3 input screen. With `recheckOf`, submits a recheck of that report instead. */
export function Check({
  recheckOf,
  notice,
}: {
  recheckOf?: string;
  notice?: string;
}) {
  const [text, setText] = useState(() => getPastedText());
  const [touched, setTouched] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [consentOpen, setConsentOpen] = useState(false);
  const consent = useConsent();
  const config = useAppConfig();
  const rules = config.data?.client;

  const problem = rules ? textProblem(text, rules) : null;
  const count = charCount(text);
  // Over 3,000 and URL-only are shown at once; “too short” only after an attempt.
  const shownProblem = problem === "too_short" && !touched ? null : problem;

  const submit = (accepted: boolean) => {
    if (!accepted) return;
    setSending(true);
    setError(null);
    setPastedText(text);
    const start = recheckOf
      ? api.recheck(recheckOf, text, true)
      : api.startReview(text, true);
    start
      .then((response) => navigate({ name: "report", id: response.report_id }))
      .catch((failure: unknown) => {
        setError(
          failure instanceof ApiFailure
            ? failure.message
            : t("error.request_failed"),
        );
        setSending(false);
      });
  };

  const onSubmit = () => {
    setTouched(true);
    if (!rules || problem) return;
    if (getConsent() === "unknown") setConsentOpen(true);
    else submit(getConsent() === "accepted");
  };

  return (
    <Page
      width="wide"
      flow="check"
      glossary
      title={recheckOf ? t("check.recheck") : t("check.title")}
    >
      <div className="grid gap-6 lg:grid-cols-[minmax(0,7fr)_minmax(0,4fr)] lg:gap-10">
        {/* Scope note stays above the input on phones (F3); right column on desktop. */}
        <aside className="lg:order-last lg:sticky lg:top-24 lg:self-start">
          <Alert>
            <GlossaryText text={t("check.scope")} />
          </Alert>
          <Card tone="outline" className="mt-4 hidden lg:block">
            <h2 className="font-semibold">{t("check.how_title")}</h2>
            <ol className="mt-4 space-y-3">
              {STAGES.map((stage, index) => (
                <li key={stage} className="flex items-center gap-3">
                  <span
                    aria-hidden
                    className="grid size-8 shrink-0 place-items-center rounded-full bg-tint-lavender text-sm font-semibold tabular-nums"
                  >
                    {index + 1}
                  </span>
                  {t(`stage.${stage}`)}
                </li>
              ))}
            </ol>
            <p className="mt-5 flex gap-2 border-t border-border pt-4 text-muted-foreground">
              <Lock aria-hidden className="mt-0.5 size-4 shrink-0" />
              {t("consent.body_keep")}
            </p>
          </Card>
        </aside>

        <Card>
          {notice && (
            <div className="mb-4">
              <Alert tone="warning">{notice}</Alert>
            </div>
          )}
          <label htmlFor="check-text" className="block text-lg font-semibold">
            {t("check.label")}
          </label>
          <textarea
            id="check-text"
            value={text}
            rows={10}
            placeholder={t("check.placeholder")}
            onChange={(e) => setText(e.target.value)}
            aria-invalid={shownProblem !== null}
            aria-describedby="check-counter check-problem"
            className="mt-3 min-h-56 w-full resize-y rounded-control border border-border-strong bg-sunken/50 p-4 text-base focus:bg-surface aria-invalid:border-danger lg:min-h-80"
          />
          <p
            id="check-counter"
            className="mt-1 text-right text-sm text-muted-foreground tabular-nums"
          >
            {t("check.counter", {
              n: count.toLocaleString("de-DE"),
              max: (rules?.text_max_chars ?? 0).toLocaleString("de-DE"),
            })}
          </p>
          <div id="check-problem">
            {shownProblem && rules && (
              <p className="mt-1 text-danger">
                {t(`check.${shownProblem}`, {
                  min: rules.text_min_chars,
                  max: rules.text_max_chars.toLocaleString("de-DE"),
                })}
              </p>
            )}
            {config.error && (
              <div className="mt-3">
                <Alert tone="warning">{config.error}</Alert>
              </div>
            )}
            {consent === "declined" && (
              <div className="mt-3">
                <Alert tone="warning">
                  <p>{t("consent.required_for_check")}</p>
                  <Button variant="link" onClick={() => setConsentOpen(true)}>
                    {t("consent.open")}
                  </Button>
                </Alert>
              </div>
            )}
          </div>
          {error && (
            <div className="mt-3">
              <Alert tone="warning">{error}</Alert>
            </div>
          )}
          <StickyActions>
            <Button
              size="lg"
              disabled={
                !rules ||
                sending ||
                problem === "too_long" ||
                problem === "url_only"
              }
              onClick={onSubmit}
            >
              <Search aria-hidden />
              {t("check.submit")}
            </Button>
          </StickyActions>
        </Card>
      </div>
      <ConsentSheet
        open={consentOpen}
        onDone={(accepted) => {
          setConsentOpen(false);
          submit(accepted);
        }}
      />
    </Page>
  );
}
