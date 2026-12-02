import { Button } from "@/components/ui/button";
import { Sheet } from "@/components/ui/sheet";
import { t } from "@/copy/t";
import { setConsent } from "@/state/session";

/** F1 consent: shown before the first request that sends user text to the AI. */
export function ConsentSheet({
  open,
  onDone,
}: {
  open: boolean;
  onDone: (accepted: boolean) => void;
}) {
  const answer = (accepted: boolean) => {
    setConsent(accepted ? "accepted" : "declined");
    onDone(accepted);
  };
  return (
    <Sheet open={open} title={t("consent.title")} onClose={() => onDone(false)}>
      <div className="space-y-3 text-base">
        <p>{t("consent.body_ai")}</p>
        <p>{t("consent.body_search")}</p>
        <p>{t("consent.body_keep")}</p>
      </div>
      <div className="mt-5 flex flex-col gap-2 sm:flex-row">
        <Button onClick={() => answer(true)}>{t("consent.accept")}</Button>
        <Button variant="outline" onClick={() => answer(false)}>
          {t("consent.decline")}
        </Button>
      </div>
    </Sheet>
  );
}
