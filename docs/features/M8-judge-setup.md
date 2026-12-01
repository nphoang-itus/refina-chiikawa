> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M8 – Judge-ready setup

**Priority:** Must · **Depends on:** all Must features

## Purpose

Judges can log in, see a complete journey immediately, try the sample inputs, and reset their account. The product stays up, within budget, through judging.

## Accounts

**Now: seeded accounts only.** There is no public sign-up.

| Role | Accounts | Created by |
| --- | --- | --- |
| `judge` | `judge1` … `judge5` | `scripts/seed_accounts.py` |
| `tester` | `tester1` … `tester8` (user tests) | same |
| `demo` | `demo` (video recording) | same |
| `admin` | team members | same |

- Login field "Email hoặc tên đăng nhập": seeded accounts have a `username` (above) and no real email.
- Passwords are readable passphrases (for example `cam-may-xanh-42`), stored as argon2 hashes and printed once for the user guide.
- Judge, tester and demo accounts have consent recorded and level `basic`, so they land on Home.
- Bearer token valid for 7 days.

**Later (D1, deferred):** public registration with email and password (`POST /auth/register`, consent and level quiz on first login), and an admin action to delete abusive accounts (`DELETE /admin/users/{id}`, admin role, deletes the user's rows and keeps shared caches).

## Seed data per judge

Fixture `seed/judge_fixture.json`, applied identically to each judge, tester and demo account:

| Item | Content |
| --- | --- |
| Verification 1 | Sample 1 with its completed report |
| Verification 2 | Ticker profile of sample 2 |
| Order A | Buy, held with H3: one picked Confirmed fact + a forecast, 80% of capital; `position-sizing` lesson |
| Order B | Revision of A at about 20% of capital, executed, "Reasoning checked" |
| Quiz attempt | `position-sizing`, score 3/3, linked to order A |
| Portfolio | Cash and position after order B |

Reports in the fixture are real pipeline outputs captured once by `scripts/pin_samples.py`, not hand-written.

## Sample inputs

Shown as chips (sample 1 and 3 on the rumor box, sample 2 on the ticker search) and in the user guide. Samples 1 and 3 carry the "TIN ĐỒN MÔ PHỎNG" badge.

| # | Input | Shows |
| --- | --- | --- |
| 1 | "Công ty CP Năng lượng Lục Vân (mã ZLV) sắp được một tập đoàn nước ngoài mua lại. Vào trước thứ Sáu, lãi 30% tuần này. Vào nhóm kín để nhận tín hiệu." | M1 Not enough evidence + M3 high risk |
| 2 | A real ticker from the universe with good news coverage (team picks) | M2 profile |
| 3 | "Quỹ Đầu tư Kim Tín Phát, đại diện công ty chứng khoán, cam kết lợi nhuận 5% mỗi tháng, bảo toàn vốn. Chuyển khoản vào STK cá nhân của chuyên viên để giữ suất." | M3 high risk |

- **Proposed fictional names:** "Công ty CP Năng lượng Lục Vân" (`ZLV`) and "Quỹ Đầu tư Kim Tín Phát". The team must confirm before use that neither name nor the ticker matches a real listed company, fund or brand (web search plus a lookup in the exchanges' listings). A unit test fails if `ZLV` appears in `tickers.csv`.
- **Pinned results:** `scripts/pin_samples.py` runs the samples through the real pipeline and pins the results in the shared caches, so they return instantly and never expire. Each pinned report shows "Kiểm tra lúc {time}" and a **Kiểm tra lại** button.

## Reset

- **Đặt lại tài khoản** in the profile menu (judge, tester and demo roles).
- `POST /accounts/me/reset`: in one transaction, delete the user's verifications (with their events, claims, evidence and fraud signals), orders and order biases, positions, quiz attempts and, if built, alerts and Q&A logs; restore cash, level and consent; re-apply the fixture. Shared caches are not touched. The token stays valid.
- A user can reset only their own account.

## Limits (`rules.yaml`, overridable in `ops_settings`)

| Limit | Default |
| --- | --- |
| Verifications per account per hour | 20 (judges 40) |
| Orders per account per hour | 30 |
| Login attempts per IP per minute | 10 (only unauthenticated endpoint) |
| Pool spend | Hard cap per pool ([ARCHITECTURE §7.1](../ARCHITECTURE.md#71-llmprovider-and-credit-pools)) |
| Kill switch | `ai_enabled = false` → cached results and the busy message |

Per-account limits only, so several judges behind one network do not block each other. Exceeding a limit returns `429` with the rate-limit message (SPEC §5.7).

## Availability

- External uptime monitor polls `/healthz` (DB and config only; no search or LLM credit).
- Daily worker job: log in as `judge1`, open the pinned sample 1 report, run one pinned search query (served from the search cache). Failure → SNS email.
- Alerts when a pool passes 80% of its cap or the search quota passes 80%.
- Admin usage page: spend per pool, search quota used, error counts, ops toggles.

## User guide (1 A4 page, PDF)

Product link, 5 judge logins, the sample inputs with what to look for, how to reset, and a one-line note that labelled prices and rumors are simulated. It also says that sample results are pinned so they open instantly, and that **Kiểm tra lại** or pasting any other text runs the agent live.

## Acceptance tests

- [ ] Fresh judge login shows the seeded journey with all fixture items.
- [ ] Reset restores exactly the fixture state (row counts and key fields compared).
- [ ] All sample inputs return pinned results instantly from a clean judge account; **Kiểm tra lại** runs a fresh check.
- [ ] Limits return 429 per account; two judges from one IP are not limited by each other.
- [ ] Kill switch serves cached results and the busy message.
- [ ] `/healthz` and the daily check spend no search or LLM credit.
- [ ] The availability job alerts when the API is stopped (tested once).
