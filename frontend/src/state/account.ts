/** Who is using the page (F8), loaded from `GET /api/me` once per page and
 *  after any sign-in change. Kept in memory only. */
import { useEffect, useSyncExternalStore } from "react";
import { api, areCookiesBlocked, type MeResponse } from "@/api/client";
import { withSession } from "@/lib/useLoad";

let me: MeResponse | null = null;
let loading: Promise<void> | null = null;
const listeners = new Set<() => void>();

export function refreshMe(): Promise<void> {
  loading = withSession(api.me).then(
    (value) => {
      me = value;
      listeners.forEach((l) => l());
    },
    () => {
      loading = null; // retried on the next page that asks
    },
  );
  return loading;
}

export function useMe(): MeResponse | null {
  const value = useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => me,
    () => null,
  );
  useEffect(() => {
    if (!loading) void refreshMe();
  }, []);
  return value;
}

/** The account sheet lives in the app bar; other places (the footer) open it. */
let sheetOpen = false;
const sheetListeners = new Set<() => void>();

export function setAccountSheet(open: boolean): void {
  sheetOpen = open;
  sheetListeners.forEach((l) => l());
}

export function useAccountSheet(): boolean {
  return useSyncExternalStore(
    (listener) => {
      sheetListeners.add(listener);
      return () => sheetListeners.delete(listener);
    },
    () => sheetOpen,
    () => false,
  );
}

/** Sign-in is offered only when the server has it configured and cookies work. */
export function canSignIn(value: MeResponse | null): boolean {
  return !!value && value.signin_available && !areCookiesBlocked();
}
