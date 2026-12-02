import { t } from "@/copy/t";

export function Disclaimer() {
  return (
    <p className="mt-10 border-t border-border pt-4 text-sm text-muted-foreground">
      {t("common.disclaimer")}
    </p>
  );
}
