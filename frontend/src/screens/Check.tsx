import { useState } from "react";
import { ApiFailure, api } from "@/api/client";
import { useAppConfig } from "@/api/config";
import { ConsentSheet } from "@/components/ConsentSheet";
import { Page } from "@/components/Page";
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
    <Page title={recheckOf ? t("check.recheck") : t("check.title")}>
      <Alert>{t("check.scope")}</Alert>
      {notice && (
        <div className="mt-3">
          <Alert tone="warning">{notice}</Alert>
        </div>
      )}
      <label htmlFor="check-text" className="mt-4 block font-medium">
        {t("check.label")}
      </label>
      <textarea
        id="check-text"
        value={text}
        rows={8}
        placeholder={t("check.placeholder")}
        onChange={(e) => setText(e.target.value)}
        aria-invalid={shownProblem !== null}
        aria-describedby="check-counter check-problem"
        className="mt-1 w-full rounded-md border border-border p-3 text-base"
      />
      <p
        id="check-counter"
        className="text-right text-sm text-muted-foreground"
      >
        {t("check.counter", {
          n: count.toLocaleString("de-DE"),
          max: (rules?.text_max_chars ?? 0).toLocaleString("de-DE"),
        })}
      </p>
      <div id="check-problem">
        {shownProblem && rules && (
          <p className="mt-1">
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
      <Button
        className="mt-4 w-full sm:w-auto"
        disabled={
          !rules || sending || problem === "too_long" || problem === "url_only"
        }
        onClick={onSubmit}
      >
        {t("check.submit")}
      </Button>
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
