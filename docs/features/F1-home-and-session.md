# F1 – Home, session and consent

**SPEC:** §3.1, §5 (session, reset), §6 (expiry), §7 (copy) · **Depends on:** none · **Extended by:** F8 (optional Google sign-in)

## Purpose

Give an anonymous visitor two equally visible entry points, an anonymous private session, a single consent step before any external AI processing, and a way to wipe everything. Signing in (F8) is optional and never placed in front of an activity.

## Home screen

| Element | Content |
| --- | --- |
| Title | `home.title`: “refina” |
| Purpose statement | `home.purpose`: one or two short sentences about practising a decision with virtual money and checking the evidence behind investment information |
| Action 1 | Card or button `home.practice`: “Thử trước khi đầu tư”, with a one-line description; opens the learning path (F9) |
| Action 2 | Card or button `home.check`: “Kiểm tra thông tin”, with a one-line description; opens F3 |
| Virtual money line | `home.virtual`: “Trải nghiệm học tập bằng tiền ảo; không có giao dịch thật.” |
| Disclaimer | `common.disclaimer` (SPEC §7) |
| Reset | Text link `session.reset`: “Xoá dữ liệu phiên này” (guests only; a signed-in user signs out or deletes the account, F8) |
| Introduction | `about.*`: the problem, the solution and the goal (SPEC §1), in short blocks; no statistic without a cited source |
| Guide | `guide.*`: numbered steps for each flow, each with an illustration drawn in code; app bar link `nav.guide` |
| How the check works | `solution.*`: the check pipeline and the rules that make a result trustworthy, each taken from SPEC §4–§7 |
| Help | `help.*`: questions and answers grouped by topic, at the bottom of home; app bar link `nav.help` |
| Sign-in | App bar entry `account.sign_in`: “Đăng nhập bằng Google” (F8); the account sheet when signed in. Hidden when Google sign-in is not configured or cookies are blocked |

Rules:

- The two actions have the same size, weight and colour; neither is visually primary.
- No onboarding, quiz, required login or personal data before either action.
- The two actions and the virtual money line are in the first screen at 1280 × 800 and at 360 px wide. The introduction, guide, how-it-works and help sections follow below and never block an action.
- `#/guide` and `#/help` open home scrolled to that section.
- No MoMo name, logo or brand assets anywhere.

## Layout

- Desktop-first, designed at 1280 px wide; still usable from 360 px wide on current mobile Chrome and Safari; no horizontal page scroll.
- Touch targets at least 44 × 44 px. Body text at least 16 px.
- Semantic HTML: headings in order, `<button>` for actions, `<label>` for every input, visible focus.
- Every page ends with the same site footer: the product name and a one-line purpose, links to both flows, the guide and help, the data and privacy answers, the disclaimer, a demo note and the illustration credit. On home it also holds the reset link. So the disclaimer sits at the bottom of the practice (F2) and report (F3) screens too. The footer carries no social links, address or other claim the product cannot back.
- The frontend is a static single-page build served by the backend on the same origin (ARCHITECTURE §8).

## Session

| Rule | Value |
| --- | --- |
| Creation | Only a `GET` request (the page itself or `GET /api/scenarios`) without a valid cookie creates a session. A `POST` or `DELETE` without a valid session cookie returns `401 no_session` and does no work |
| Token | 32 random bytes, URL-safe base64; only its SHA-256 hash is stored |
| Cookie | `refina_session`; `HttpOnly`, `Secure` (release), `SameSite=Lax`, `Path=/`, `Max-Age` = session lifetime |
| Lifetime | Guest: 24 hours from creation *(config)*, not extended by activity. Signed in: 30 days from sign-in *(config)* (F8) |
| Expired or unknown token | Treated as no session: a new one is issued; data of the old one is unreadable and deleted on the next cleanup (F6) |
| Origin check | `POST` and `DELETE` requests must carry an `Origin` header equal to the configured public origin; otherwise `403 origin_rejected`. Allowed origins are a config list: the release origin, plus the local origin in development and tests |
| Cookies blocked | Detected when a request returns `401 no_session` right after the page created a session. Practice reading, choices and maths still work in the browser; reflections (AI or authored, both served by the server) and text check show `session.cookies_blocked`: “Trình duyệt đang chặn cookie nên chưa thể dùng phần cần máy chủ. Bạn vẫn có thể thực hành tính toán.” |

## Consent

One consent step per page session, kept only in browser memory (a JavaScript variable, never in storage or on the server).

| Item | Rule |
| --- | --- |
| When | Immediately before the first request that would send user text to the AI provider: the first AI reflection (F2), the first AI lesson (F9) or the first text check (F3). Never before local practice maths |
| Copy | `consent.title`, `consent.body`, `consent.accept`: “Đồng ý và tiếp tục”, `consent.decline`: “Không đồng ý” |
| Body content | Names the configured AI provider and search provider and where they process data (when known); says that pasted text and practice reasons go to the AI provider, that only selected keywords go to search, and that refina keeps a private snapshot for 24 hours. It never promises provider terms that were not verified (SPEC §7). Storing reasons is a separate consent (F8) |
| Accept | Sets `ai_consent = true` for the rest of the page session; every request carries it |
| Decline | Practice continues with authored reflections (F2) and authored lessons (F9). Text check cannot be submitted; the form shows `consent.required_for_check` and the consent sheet can be reopened |
| Server | A request with `ai_consent = false` never reaches an LLM or search provider (F2 returns curated, F3 returns `422 consent_required`) |

The consent sheet is an in-page panel, never a browser `alert`/`confirm`.

## Reset

| Step | Behaviour |
| --- | --- |
| Confirm | In-page panel: `session.reset_confirm` with “Xoá” and “Huỷ” |
| Request | `DELETE /api/session` (origin-checked) |
| Server | Deletes the session's snapshots, guest progress (F8) and idempotency records, releases nothing already spent, ends the session and sets an expired cookie; returns `204` |
| Browser | Clears in-memory pasted text, practice state and consent, then returns to home with `session.reset_done`: “Đã xoá dữ liệu của phiên này.” |

Usage counters for quotas are kept (they hold no user content) so a reset is not a way around per-IP limits.

## API

| Method | Path | Response |
| --- | --- | --- |
| GET | `/healthz` | `200 {"status":"ok","db":"ok"}`, or `503` if SQLite is not writable. No external call, no credit use |
| DELETE | `/api/session` | `204`; `403 origin_rejected` |

## Edge cases

| Case | Behaviour |
| --- | --- |
| Two tabs open | Same cookie, same session; consent is per tab |
| Reset in one tab | Other tab's next request gets a new session; its saved report IDs return `404` |
| Page reload | Consent, pasted text and practice state are gone; saved reports stay readable until expiry |

## Acceptance tests

- [ ] Home at 1280 × 800 and at 360 px shows both actions with equal prominence and the virtual money line in the first screen, and the disclaimer on the page; no horizontal scroll.
- [ ] The app bar links “Hướng dẫn” and “Trợ giúp” open home at the guide and help sections.
- [ ] A fresh browser reaches the learning path, a practice scenario and text check without login or personal data.
- [ ] The cookie is `HttpOnly`, `SameSite=Lax`, `Secure` on the release origin; the database holds only the token hash.
- [ ] A session older than 24 hours cannot read its reports.
- [ ] `POST` with a foreign `Origin` returns `403` and does no work.
- [ ] `POST` without a session cookie returns `401 no_session` and creates no session row.
- [ ] No request with `ai_consent = false` reaches a mocked LLM or search provider.
- [ ] Declining consent still lets the user finish a practice scenario.
- [ ] Reset deletes the session's snapshots (a saved report ID returns `404`) and clears browser state.
- [ ] `/healthz` makes no outbound network call (asserted with mocked providers).
