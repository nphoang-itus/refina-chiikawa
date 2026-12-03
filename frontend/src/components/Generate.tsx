import { useState } from "react";
import { ArrowRight, Sparkles } from "lucide-react";
import { ApiFailure, api, type PathResponse } from "@/api/client";
import { ConsentSheet } from "@/components/ConsentSheet";
import { Alert } from "@/components/ui/alert";
import { Button, ButtonLink } from "@/components/ui/button";
import { t } from "@/copy/t";
import { href, navigate } from "@/lib/router";
import { getConsent } from "@/state/session";

/** The authored lesson to review for a topic, if the topic has one. */
export function reviewHref(path: PathResponse, topicId: string): string | null {
  const lesson = path.lessons.find((l) => l.topic_id === topicId);
  return lesson ? href({ name: "practice", id: lesson.id }) : null;
}

/**
 * “Tạo tình huống luyện thêm” (F11): asks for AI consent first, then asks the
 * server to write a checked fictional scenario and opens it. Without consent,
 * or when generation fails, it offers the authored review of the topic.
 */
export function GenerateButton({
  path,
  topicId,
  size,
  label = t("path.generate"),
}: {
  path: PathResponse;
  topicId: string | null;
  size?: "lg";
  label?: string;
}) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<{
    text: string;
    review: string | null;
  } | null>(null);

  const run = (accepted: boolean) => {
    setProblem(null);
    if (!accepted) {
      setProblem({
        text: t("generated.consent_required"),
        review: topicId ? reviewHref(path, topicId) : null,
      });
      return;
    }
    setBusy(true);
    api.generate(topicId, true).then(
      (scenario) => navigate({ name: "practice", id: scenario.id }),
      (error: unknown) => {
        setBusy(false);
        const fallback =
          error instanceof ApiFailure
            ? (error.fallbackTopicId ?? topicId)
            : topicId;
        setProblem({
          text: t("generated.unavailable"),
          review: fallback ? reviewHref(path, fallback) : null,
        });
      },
    );
  };

  const start = () => {
    const consent = getConsent();
    if (consent === "unknown") setAsking(true);
    else run(consent === "accepted");
  };

  return (
    <div>
      <Button size={size} disabled={busy} onClick={start}>
        <Sparkles aria-hidden />
        {busy ? t("generated.generating") : label}
        {!busy && <ArrowRight aria-hidden />}
      </Button>
      {problem && (
        <Alert tone="warning" className="mt-4">
          <p>{problem.text}</p>
          {problem.review && (
            <ButtonLink
              variant="outline"
              className="mt-3"
              href={problem.review}
            >
              {t("generated.review")}
            </ButtonLink>
          )}
        </Alert>
      )}
      <ConsentSheet
        open={asking}
        onDone={(accepted) => {
          setAsking(false);
          run(accepted);
        }}
      />
    </div>
  );
}
