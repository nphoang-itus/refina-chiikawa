import { useEffect, useState } from "react";
import { api, type ScenariosResponse } from "@/api/client";
import { t } from "@/copy/t";

export type ClientRules = ScenariosResponse["client"];

/** `GET /api/scenarios` once per page session: scenarios, budget rules and the
 *  config numbers the page needs (`client`). It also creates the session (F1). */
let cached: Promise<ScenariosResponse> | null = null;

export function loadAppConfig(): Promise<ScenariosResponse> {
  cached ??= api.scenarios().catch((error: unknown) => {
    cached = null;
    throw error;
  });
  return cached;
}

export function useAppConfig(): {
  data: ScenariosResponse | null;
  error: string | null;
} {
  const [data, setData] = useState<ScenariosResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    loadAppConfig().then(
      (value) => live && setData(value),
      (e: unknown) =>
        live &&
        setError(e instanceof Error ? e.message : t("error.request_failed")),
    );
    return () => {
      live = false;
    };
  }, []);
  return { data, error };
}
