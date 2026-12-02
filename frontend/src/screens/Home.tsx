import { useState } from "react";
import { api } from "@/api/client";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/sheet";
import { Page } from "@/components/Page";
import { t } from "@/copy/t";
import { href } from "@/lib/router";
import { clearPageState } from "@/state/session";

function Action({
  to,
  title,
  description,
}: {
  to: string;
  title: string;
  description: string;
}) {
  return (
    <a
      href={to}
      className="flex min-h-24 flex-col justify-center rounded-lg border border-border p-4 hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring"
    >
      <span className="text-lg font-semibold">{title}</span>
      <span className="mt-1 text-base text-muted-foreground">
        {description}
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

  return (
    <Page title={t("home.title")} back={false}>
      <p className="text-base">{t("home.purpose")}</p>
      {message && (
        <div className="mt-4">
          <Alert>{message}</Alert>
        </div>
      )}
      <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Action
          to={href({ name: "practice", id: null })}
          title={t("home.practice")}
          description={t("home.practice_desc")}
        />
        <Action
          to={href({ name: "check" })}
          title={t("home.check")}
          description={t("home.check_desc")}
        />
      </div>
      <p className="mt-6 text-base">{t("home.virtual")}</p>
      <Button
        variant="link"
        className="mt-4"
        onClick={() => setConfirming(true)}
      >
        {t("session.reset")}
      </Button>
      <Sheet
        open={confirming}
        title={t("session.reset")}
        onClose={() => setConfirming(false)}
      >
        <p>{t("session.reset_confirm")}</p>
        <div className="mt-5 flex gap-2">
          <Button onClick={() => void reset()}>{t("session.reset_yes")}</Button>
          <Button variant="outline" onClick={() => setConfirming(false)}>
            {t("session.reset_no")}
          </Button>
        </div>
      </Sheet>
    </Page>
  );
}
