import { useEffect, useState } from "react";
import { CircleUserRound, Download, LogIn, LogOut, Trash2 } from "lucide-react";
import { ApiFailure, api } from "@/api/client";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClass } from "@/components/ui/button";
import { Sheet } from "@/components/ui/sheet";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatVietnamTime } from "@/lib/format";
import {
  canSignIn,
  refreshMe,
  setAccountSheet,
  useAccountSheet,
  useMe,
} from "@/state/account";
import { clearPageState } from "@/state/session";

const START = "/api/auth/google/start";

/** The storage-consent question is asked after sign-in until it is answered
 *  (F8); the flag keeps it to one showing per page session. */
let storeAsked = false;

/** Sign-in notice (F8): what is stored, why, how long, control, demo. */
export function SignInNotice({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const retention = useMe()?.retention;
  return (
    <Sheet open={open} title={t("account.notice_title")} onClose={onClose}>
      <div className="space-y-3">
        <p>{t("account.notice_why")}</p>
        <p className="font-medium">{t("account.notice_stored")}</p>
        <ul className="list-disc space-y-1.5 pl-5">
          {["key", "progress", "reasons", "consent"].map((item) => (
            <li key={item}>{t(`account.notice_item_${item}`)}</li>
          ))}
        </ul>
        {retention && (
          <p>
            {t("account.notice_how_long", {
              session_days: retention.signed_in_session_days,
              inactive_days: retention.inactive_account_days,
            })}
          </p>
        )}
        <p>{t("account.notice_control")}</p>
        <p className="text-muted-foreground">{t("account.notice_demo")}</p>
      </div>
      {/* Equal weight: same size and style for both answers. */}
      <div className="mt-5 grid gap-2 sm:grid-cols-2">
        <Button variant="outline" onClick={onClose}>
          {t("account.cancel")}
        </Button>
        <Button variant="outline" onClick={() => window.location.assign(START)}>
          {t("account.continue_google")}
        </Button>
      </div>
    </Sheet>
  );
}

/** App-bar entry: sign-in for guests, the account sheet when signed in.
 *  Hidden when sign-in is not configured or cookies are blocked (F8). */
export function AccountEntry() {
  const me = useMe();
  const [notice, setNotice] = useState(false);
  const sheet = useAccountSheet();
  const setSheet = setAccountSheet;
  const [askStore, setAskStore] = useState(false);

  useEffect(() => {
    if (me?.signed_in && me.store_reasons_answered === false && !storeAsked) {
      storeAsked = true;
      setAskStore(true);
    }
  }, [me]);

  if (!me) return null;
  if (me.signed_in)
    return (
      <>
        <button
          type="button"
          onClick={() => setSheet(true)}
          className={buttonClass({ variant: "ghost", className: "px-3" })}
        >
          <CircleUserRound aria-hidden />
          <span className="hidden sm:inline">{t("account.account")}</span>
          <span className="sr-only sm:hidden">{t("account.account")}</span>
        </button>
        <AccountSheet open={sheet} onClose={() => setSheet(false)} />
        <StoreReasonsSheet open={askStore} onClose={() => setAskStore(false)} />
      </>
    );
  if (!canSignIn(me)) return null;
  return (
    <>
      <button
        type="button"
        onClick={() => setNotice(true)}
        className={buttonClass({ variant: "outline", className: "px-4" })}
      >
        <LogIn aria-hidden />
        <span className="hidden sm:inline">{t("account.sign_in")}</span>
        <span className="sr-only sm:hidden">{t("account.sign_in")}</span>
      </button>
      <SignInNotice open={notice} onClose={() => setNotice(false)} />
    </>
  );
}

/** Footer link to the account sheet, shown only when signed in (F1 footer). */
export function AccountLink({ className }: { className?: string }) {
  const me = useMe();
  if (!me?.signed_in) return null;
  return (
    <button
      type="button"
      onClick={() => setAccountSheet(true)}
      className={className}
    >
      {t("account.account")}
    </button>
  );
}

/** The path's optional sign-in card (F8: app bar and path screen only). */
export function SignInCard() {
  const me = useMe();
  const [notice, setNotice] = useState(false);
  if (!me || me.signed_in || !canSignIn(me)) return null;
  return (
    <div className="rounded-card border border-border bg-surface p-4 sm:p-6">
      <h2 className="text-lg font-semibold">{t("account.path_title")}</h2>
      <p className="mt-2 text-muted-foreground">{t("account.path_body")}</p>
      <Button
        variant="outline"
        className="mt-4"
        onClick={() => setNotice(true)}
      >
        <LogIn aria-hidden />
        {t("account.sign_in")}
      </Button>
      <SignInNotice open={notice} onClose={() => setNotice(false)} />
    </div>
  );
}

function StoreReasonsSheet({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [error, setError] = useState<string | null>(null);
  const answer = (store: boolean) => {
    // Both answers are saved, so the question is not asked again (F8).
    api.setStoreReasons(store).then(
      () => refreshMe().then(onClose),
      (e: unknown) =>
        setError(
          e instanceof ApiFailure ? e.message : t("error.request_failed"),
        ),
    );
  };
  return (
    <Sheet
      open={open}
      title={t("account.store_reasons_title")}
      onClose={onClose}
    >
      <p>{t("account.store_reasons_body")}</p>
      {error && (
        <div className="mt-3">
          <Alert tone="warning">{error}</Alert>
        </div>
      )}
      <div className="mt-5 grid gap-2 sm:grid-cols-2">
        <Button variant="outline" onClick={() => answer(false)}>
          {t("account.store_off")}
        </Button>
        <Button variant="outline" onClick={() => answer(true)}>
          {t("account.store_on")}
        </Button>
      </div>
    </Sheet>
  );
}

function AccountSheet({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const me = useMe();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!me?.signed_in) return null;

  const run = (work: () => Promise<void>, after?: () => void) => {
    setBusy(true);
    setError(null);
    work()
      .then(
        () => after?.(),
        (e: unknown) =>
          setError(
            e instanceof ApiFailure ? e.message : t("error.request_failed"),
          ),
      )
      .finally(() => setBusy(false));
  };
  // Signing out or deleting ends the session: clear page memory, go home.
  // A full page load is needed: the old cookie is gone, and only the page
  // request issues a new guest session (F8 "Sign out"); without it the next
  // sign-in start fails with no_session.
  const leave = () => {
    clearPageState();
    onClose();
    window.location.assign("/");
  };

  return (
    <Sheet
      open={open}
      title={t("account.account")}
      onClose={() => {
        setConfirming(false);
        onClose();
      }}
    >
      <p className="font-medium">{t("account.signed_in")}</p>
      {me.created_at && (
        <p className="text-sm text-muted-foreground">
          {t("account.since", { time: formatVietnamTime(me.created_at) })}
        </p>
      )}

      <label className="mt-5 flex min-h-11 cursor-pointer items-start justify-between gap-4 rounded-control border border-border p-4">
        <span>
          <span className="block font-medium">{t("account.store_label")}</span>
          <span className="block text-sm text-muted-foreground">
            {t("account.store_hint")}
          </span>
        </span>
        <input
          type="checkbox"
          role="switch"
          checked={!!me.store_reasons}
          disabled={busy}
          onChange={(e) =>
            run(async () => {
              await api.setStoreReasons(e.target.checked);
              await refreshMe();
            })
          }
          className="mt-1 size-5 shrink-0 accent-accent"
        />
      </label>

      {error && (
        <div className="mt-3">
          <Alert tone="warning">{error}</Alert>
        </div>
      )}

      <div className="mt-5 grid gap-2">
        <a
          href="/api/me/export"
          download
          className={buttonClass({ variant: "outline" })}
        >
          <Download aria-hidden />
          {t("account.export")}
        </a>
        <Button
          variant="outline"
          disabled={busy}
          onClick={() => run(api.signOut, leave)}
        >
          <LogOut aria-hidden />
          {t("account.sign_out")}
        </Button>
        {!confirming && (
          <Button
            variant="danger"
            disabled={busy}
            onClick={() => setConfirming(true)}
          >
            <Trash2 aria-hidden />
            {t("account.delete")}
          </Button>
        )}
      </div>

      {confirming && (
        <div
          role="alertdialog"
          aria-label={t("account.delete")}
          className={cn("mt-4 rounded-control border border-danger p-4")}
        >
          <p>{t("account.delete_confirm")}</p>
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            <Button
              variant="danger"
              disabled={busy}
              onClick={() => run(api.deleteAccount, leave)}
            >
              {t("account.delete_yes")}
            </Button>
            <Button variant="outline" onClick={() => setConfirming(false)}>
              {t("account.cancel")}
            </Button>
          </div>
        </div>
      )}
    </Sheet>
  );
}
