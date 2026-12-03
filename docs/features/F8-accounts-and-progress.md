# F8 – Accounts and progress

**SPEC:** §1, §2, §3.1, §5, §6, §7 · **Depends on:** F1 (session), F6 (idempotency, quotas, retention) · **Used by:** F9, F10

## Purpose

Let a visitor learn as a guest with no personal data, and optionally sign in with Google to keep learning progress across visits and devices. Store as little as possible, say plainly what is stored and why, and let the user see and delete it at any time. This is a contest demo: it never needs real personal data beyond what Google sign-in returns, and the account store is wiped when the demo ends.

## Modes

| Mode | How | Progress kept | Lifetime |
| --- | --- | --- | --- |
| Guest | Default. The anonymous session from F1 | On the server, tied to the session: completed scenarios, choices, lessons, quiz answers, mastery. **Never reasons** | Session lifetime, 24 h *(config)* |
| Signed in | “Đăng nhập bằng Google” | Same, tied to the account; reasons only with the separate storage consent below | Signed-in session 30 days *(config)*; account data until deletion or 90 days without sign-in *(config)* |

Nothing in either flow requires signing in. The sign-in entry sits in the app bar and on the learning path screen, never in front of an activity.

## What is stored

| Data | Guest | Account | Notes |
| --- | --- | --- | --- |
| Account key | – | HMAC-SHA256 of the Google `sub` with a server secret | No email, name, picture or Google token is stored |
| Notice and consent records | – | Notice version and time accepted; storage-consent version, state and time | Needed to show what the user agreed to |
| Completed scenarios | Yes | Yes | Scenario id, choice, allocation percentage, time |
| Reasons | **No** | Only with storage consent | Preset id or custom text; deleted at once when consent is withdrawn |
| Lessons | Yes | Yes | Generated or authored lesson shown to the user (F9) |
| Quiz answers and mastery | Yes | Yes | Question id, chosen option, correct or not, time; mastery per topic (F9) |
| Generated scenarios | Yes | Yes | The fictional scenario written for the user, its topic and habit, time (F11); habits themselves are computed, not stored (F9) |
| Pasted check text | No | No | Unchanged: never stored (SPEC §5) |

## Google sign-in

OpenID Connect authorization code flow with PKCE, handled entirely by the backend. Scope `openid` only.

| Step | Behaviour |
| --- | --- |
| Notice | Tapping sign-in opens an in-page sheet `account.notice_*`: what is stored (table above), why (to keep learning progress), for how long, that reasons are stored only if the user turns it on later, how to view and delete the data, and that this is a demo whose data is deleted when the demo ends. Buttons `account.continue_google` and `account.cancel`, equal weight |
| Start | `GET /api/auth/google/start` (session required). Creates `state`, `nonce` and a PKCE verifier, stores them with the session for 10 minutes *(config)*, and redirects to Google's authorization endpoint with `prompt=select_account` |
| Callback | `GET /api/auth/google/callback?code&state`. Rejects a missing, expired or mismatched `state`. Exchanges the code at Google's token endpoint (client secret on the server only), verifies the ID token signature against Google's published keys, `iss`, `aud` = client id, `exp` and `nonce`. Uses only `sub`, then discards every token |
| Account | Looks up the account by key; creates it if new, recording the notice version |
| Merge | Moves the guest session's progress (scenarios, lessons, quiz answers) into the account; mastery is recomputed from the merged answers. Duplicate lesson ids are kept once |
| Session | Rotates the session: a new token and cookie linked to the account, lifetime 30 days *(config)*; the old guest session is deleted |
| Return | Redirects to `/#/path`. Any failure redirects to `/#/path?signin=failed` and shows `account.signin_failed`; the guest session and its progress are unchanged |

Sign-in attempts are limited per IP, 20 per hour *(config)* (`429 signin_quota`).

## Storage consent for reasons

- Asked once after the first sign-in, in an in-page sheet `account.store_reasons_*`, default off, until the user answers; both answers are saved with `PUT /api/me/settings`, and `GET /api/me` reports `store_reasons_answered`. It says that chosen and written reasons will be kept with the user's progress so they can be read again, and that turning it off deletes them.
- Changed later in the account sheet. Turning it off deletes every stored reason at once.
- Independent of AI consent (F1): AI consent covers sending text to the AI provider for this page session; storage consent covers keeping reasons on refina's server.

## Account sheet

Opened from the app bar when signed in: `account.signed_in` (“Đã đăng nhập bằng Google”), the storage-consent switch, `account.export` (download my data), `account.sign_out`, `account.delete`.

| Action | Behaviour |
| --- | --- |
| Export | `GET /api/me/export` returns a JSON file with everything in “What is stored” for this account |
| Sign out | `POST /api/auth/sign-out`: ends the session and sets an expired cookie; the next request starts a guest session |
| Delete | Confirm panel `account.delete_confirm` with “Xoá tài khoản” and “Huỷ”; `DELETE /api/me` deletes the account and all its data at once, ends the session and returns `204`. Usage and quota counters are kept (no user content, F6) |

Guest reset (F1 `DELETE /api/session`) deletes the guest session's progress too.

## API

| Method | Path | Response |
| --- | --- | --- |
| GET | `/api/me` | `{ "signed_in": false, "signin_available": bool, "retention": {…} }` or `{ "signed_in": true, "signin_available": bool, "retention": {…}, "store_reasons": bool, "store_reasons_answered": bool, "created_at": "…" }`; `retention` is `{ "signed_in_session_days", "inactive_account_days" }` from config, so the sign-in notice states how long data is kept |
| GET | `/api/auth/google/start` | `302` to Google; `401 no_session`; `429 signin_quota`; `503 signin_unavailable` when the client is not configured |
| GET | `/api/auth/google/callback` | `302` to `/#/path` or `/#/path?signin=failed` |
| POST | `/api/auth/sign-out` | `204` |
| PUT | `/api/me/settings` | Body `{ "store_reasons": bool }` → `200` with the new settings; `401 not_signed_in` |
| GET | `/api/me/export` | `200` JSON attachment; `401 not_signed_in` |
| DELETE | `/api/me` | `204`; `401 not_signed_in` |

State-changing endpoints follow F1 (origin check, session required). The two GET auth endpoints are protected by `state`, `nonce` and PKCE instead of the origin check.

## Retention

| Data | Kept | Removal |
| --- | --- | --- |
| Guest progress | With the guest session, 24 h *(config)* | Session expiry, reset, or merge on sign-in |
| Account and its data | Until deletion, or 90 days after the last sign-in *(config)* | `DELETE /api/me`; bounded cleanup during writes (F6); `python -m app.ops accounts purge` deletes every account when the demo ends |
| Sign-in `state`/`nonce`/verifier | 10 minutes *(config)* | Used once, then deleted |

## Edge cases

| Case | Behaviour |
| --- | --- |
| Signed in on two devices | Two sessions linked to one account; progress is shared |
| Account deleted on one device | The other device's next request finds no account and becomes a guest |
| Callback opened twice (back button) | The second use finds no `state` and fails safely |
| Cookies blocked | Sign-in is not offered; F1 cookies-blocked message |
| Google not configured | Sign-in entry hidden; `GET /api/me` still works |

## Acceptance tests

- [ ] Every learning activity works as a guest without signing in.
- [ ] Mocked Google: a valid callback creates one account, merges guest progress and rotates the session cookie.
- [ ] Callback with a wrong `state`, wrong `nonce`, wrong `aud`, expired token or bad signature is rejected and the guest session is unchanged.
- [ ] The database holds no email, name, Google token or raw `sub`.
- [ ] Guests never have a stored reason; signed-in users have one only with storage consent on; turning it off deletes them.
- [ ] Export returns exactly the stored data of that account and nothing of another account.
- [ ] `DELETE /api/me` removes the account and all its rows; quota counters remain.
- [ ] An account unused for longer than the configured period is deleted by the bounded cleanup.
- [ ] Sign-in attempts above the IP limit return `429 signin_quota`.
