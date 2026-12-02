import { useCallback, useEffect, useRef, useState } from "react";
import { ApiFailure, api } from "@/api/client";
import type { ReviewState } from "@/api/reviews";
import { POLL_INTERVAL_MS, STILL_RUNNING_AFTER_MS } from "@/lib/limits";

export interface RunView {
  state: ReviewState | null;
  failure: ApiFailure | null;
  stillRunning: boolean;
  reload: () => void;
}

/**
 * Follow `GET /api/reviews/{id}` every 2 s while the page is visible; stop on
 * `done` or `failed`. Stages come only from the server (F3 “Waiting state”).
 */
export function useReviewRun(id: string): RunView {
  const [state, setState] = useState<ReviewState | null>(null);
  const [failure, setFailure] = useState<ApiFailure | null>(null);
  const [stillRunning, setStillRunning] = useState(false);
  const [generation, setGeneration] = useState(0);
  const started = useRef(Date.now());

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    let cancelled = false;
    started.current = Date.now();
    setState(null);
    setFailure(null);
    setStillRunning(false);

    const poll = async () => {
      timer = undefined;
      if (cancelled || document.visibilityState === "hidden") return;
      try {
        const next = await api.review(id);
        if (cancelled) return;
        setState(next);
        if (next.state !== "running") return;
        if (Date.now() - started.current > STILL_RUNNING_AFTER_MS) {
          setStillRunning(true);
          return;
        }
      } catch (error) {
        if (cancelled) return;
        if (error instanceof ApiFailure && error.code !== "network") {
          setFailure(error);
          return;
        }
      }
      timer = setTimeout(poll, POLL_INTERVAL_MS);
    };
    const onVisible = () => {
      if (document.visibilityState === "visible" && timer === undefined)
        void poll();
    };

    void poll();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      cancelled = true;
      if (timer !== undefined) clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [id, generation]);

  const reload = useCallback(() => setGeneration((n) => n + 1), []);
  return { state, failure, stillRunning, reload };
}
