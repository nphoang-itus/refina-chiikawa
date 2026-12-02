import { Info } from "lucide-react";
import { t } from "@/copy/t";

export function Disclaimer() {
  return (
    <p className="flex gap-2 text-sm text-muted-foreground">
      <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
      <span>{t("common.disclaimer")}</span>
    </p>
  );
}
