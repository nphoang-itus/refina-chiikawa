import { useEffect, useState } from "react";
import { ApiFailure } from "@/api/client";
import { loadAppConfig } from "@/api/config";
import { t } from "@/copy/t";

export type Load<T> =
  | { state: "loading" }
  | { state: "error"; message: string; status: number }
  | { state: "ready"; data: T };

/** Runs `fetcher` when `key` changes; `reload()` runs it again. */
export function useLoad<T>(
  fetcher: () => Promise<T>,
  key: string,
): [Load<T>, () => void] {
  const [load, setLoad] = useState<Load<T>>({ state: "loading" });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let live = true;
    fetcher().then(
      (data) => live && setLoad({ state: "ready", data }),
      (error: unknown) =>
        live &&
        setLoad({
          state: "error",
          status: error instanceof ApiFailure ? error.status : 0,
          message:
            error instanceof Error ? error.message : t("error.request_failed"),
        }),
    );
    return () => {
      live = false;
    };
    // `fetcher` is recreated each render; `key` and `tick` decide a new load.
  }, [key, tick]);
  return [load, () => setTick((n) => n + 1)];
}

/** Only `GET /api/scenarios` creates a session (F1); load it before any other
 *  GET that needs one, so a page opened directly by its address works. */
export function withSession<T>(fetcher: () => Promise<T>): Promise<T> {
  return loadAppConfig().then(fetcher);
}
