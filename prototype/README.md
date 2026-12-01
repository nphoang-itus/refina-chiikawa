# FinMirror – Prototype

> Historical visual reference for the earlier product scope. Current production scope is [SPEC-en.md](../docs/SPEC-en.md); the flows/rules below are not active requirements and this prototype is not production code.

A clickable prototype covering every Must feature and flow, so the team can see the product and judge it as a user before the real build. It is **not** the product: there is no backend, no LLM and no web search.

## Open it

Open `prototype/index.html` in a browser (double-click, or `open prototype/index.html`). No install or build step. State is kept in the browser's localStorage; **Tài khoản → Xoá dữ liệu prototype** resets everything. The layout is a phone app: on a desktop browser it shows a centred 440 px frame, so open DevTools device mode (or a phone) for the real feel. The Be Vietnam Pro font loads from Google Fonts; offline it falls back to the system font.

## Accounts (any password)

| Account | Use it to see |
| --- | --- |
| `judge1`–`judge5` | The judge experience: seeded journey (sample 1 check, ZMT profile, held order → revision, finished lesson), reset button |
| `newuser` | First run: consent, level quiz, "how it works" card, empty states |
| `admin` | Admin page: kill switch, usage, credit pools, illustrative benchmark |

## What is real and what is mocked

| Real logic (as specified in the docs) | Mocked |
| --- | --- |
| Sentence splitter (keeps "1.000.000đ", "TP.HCM") | Claim extraction: keyword heuristics instead of the `decompose` LLM task |
| M3 fraud lexicon with strong/weak patterns and merge rules | Search and reading: a small built-in knowledge base (`js/data.js` → `FM.KB`) instead of the web |
| Verdict rules (SPEC §4.3, 7-row order), same-origin grouping, staleness, tier 3 never counts | Explanations: templates per level instead of the `explain` LLM task |
| M2 section status and key-facts rule | Bias detection: phrase lists instead of the `bias` LLM task |
| M4 hold rules H1–H3, bias catalog order, lesson assignment, gaps and repeat-after-lesson, evidence share, re-validation at execution | Timing: a check takes a few seconds instead of 1–2 minutes |
| License check for named funds and securities companies, rumors verified before they are shown, early fraud result |
| M5 quiz grading and the "Vì sao bạn nhận bài này" block, M6 level switching, M7 metrics, knowledge gaps and compare, M8 pinned samples, reset and kill switch | Prices: fixed simulated prices; costs and the benchmark table on the admin page are illustrative |

**All companies, tickers, domains and articles are fictional** (`ZMT`, `ZHD`, `ZKN`, `ZLV`, `ZQB`, domains ending in `.example`). The prototype only "knows" these 5 tickers. Any other text still gets a real fraud check, but its facts come back as "Chưa đủ bằng chứng".

## Things to try

| # | Try | You should see |
| --- | --- | --- |
| 1 | Trang chủ → first card in "Thử với tin mẫu" | Pinned result instantly: high-risk fraud card with 3 highlighted signals, the acquisition claim "Chưa đủ bằng chứng" (forum sources only), a forecast that is not verified, a "Kiểm tra lại" button |
| 2 | Tab Kiểm tra → chip "Nghe nói ZHD sắp bị đình chỉ…" → Kiểm tra ngay | Live progress per claim, then "Bị bác bỏ" because the official source says otherwise |
| 3 | "ZMT báo lãi… chia cổ tức…" | One sentence split into 2 facts, both "Đã xác nhận"; a note that 2 articles quoting one origin count as 1 source |
| 4 | "ZHD vừa được cấp phép thuốc mới…" | "Các nguồn mâu thuẫn" + a forecast |
| 5 | Kiểm tra → Mã cổ phiếu → `ZHD`, `ZKN`, `ZQB`, or type `ABC` | Found / Partial / Not found sections, stale news, analyst-rating hiding (ZMT), rumors shown with their verdicts |
| 6 | Tap the **Aa** button on any report (bottom sheet) | Explanations change; verdicts and evidence do not |
| 7 | Hồ sơ mã → Đặt lệnh mô phỏng → pick facts, write "Nghe nói… ai cũng mua… giá từng 60k nên sẽ về lại. Vào ngay kẻo lỡ" | Held order with several biases, challenge questions, a lesson, and Sửa lệnh / Vẫn đặt / Huỷ (the last two ask for confirmation) |
| 8 | Buy with > 30% of the portfolio (watch the allocation bar and its 30% marker while you change the quantity) | H3 hold and the "Dồn vốn quá tập trung" bias |
| 9 | Hành trình → So sánh hai quyết định | The held order vs its revision side by side, with differences highlighted |
| 10 | `admin` → turn AI off → check new text | Busy message plus the lexicon-only fraud result; samples still work from cache |
| 11 | Kiểm tra → paste sample 3 with one extra word (so it is not cached) | The fraud card appears on the progress screen first, marked "Kết quả sơ bộ"; the report adds a "Kiểm tra giấy phép" card: the fund is not found in official sources |
| 12 | Chip "Công ty Chứng khoán Sao Bắc tặng 2 triệu…" | The license check is "Đã xác nhận", with the warning that scammers impersonate licensed firms |
| 13 | Hồ sơ mã `ZHD` or `ZLV` → "Tin đồn đang lan truyền" | Every rumor has a verdict; the ZHD suspension rumor is "Bị bác bỏ" by the exchange |
| 14 | `judge1` → buy 1,000 ZMT with any fact | Held by H3 with "Bạn đã học bài … nhưng lần này vẫn mắc lại"; the lesson opens with "Vì sao bạn nhận bài này"; Hành trình → "Kiến thức cần bổ sung" shows "Mắc lại sau khi học" |

## Screen map

| Tab | Screens |
| --- | --- |
| Trang chủ | Virtual-asset card, 4 shortcuts, sample cards, recent checks, "how it works" for new users |
| Kiểm tra | Text mode (paste, counter, quick-try chips) and ticker mode (searchable list) → progress screen → report |
| Đầu tư | Portfolio, positions with weights, order list → order form → Decision Mirror result → lesson |
| Hành trình | 3 metrics, compare banner, timeline grouped by day → compare screen |
| Tài khoản | Explanation level, lessons, admin (admin only), reset, wipe, log out |

UX rules used throughout: one primary action per screen in a fixed bottom bar; the conclusion first in a coloured summary, details behind "Xem nguồn"; destructive or irreversible choices (Vẫn đặt, Huỷ, reset) confirm in a bottom sheet; every detail screen has a back button to a fixed parent.

## Trial-use evaluation

Give each tester (ideally someone aged 18–30 who is new to investing) a fresh `newuser` session and 10–15 minutes, without explaining the product first. Then ask:

1. After the first screen, what did you think FinMirror does?
2. Was the result of a rumor check clear in one glance? What did "Chưa đủ bằng chứng" mean to you?
3. Did you open the evidence? Did the source types (Nguồn chính thức / Báo chí / Diễn đàn – MXH) help?
4. When your order was held, did it feel helpful or annoying? Would you revise, place anyway or cancel, and why?
5. Was the lesson the right length? Did the quiz feel useful?
6. Did any wording feel like investment advice, or feel unclear?
7. Which screen would you remove? What did you look for and not find?
8. On a scale of 1–5, how likely are you to use this before acting on a tip from a group chat?

Note where testers hesitate or tap the wrong thing; those are the first things to fix in the real build.

## Files

| File | Content |
| --- | --- |
| `index.html` | Entry point |
| `styles.css` | Mobile e-wallet style: blue primary, cards, tab bar, sticky action bar, bottom sheets |
| `js/data.js` | Copy, fictional universe and knowledge base, fraud lexicon, lessons, quizzes |
| `js/engine.js` | Rules: splitter, fraud check, verdicts, reports, Mirror |
| `js/app.js` | Screens, router, simulated runs, localStorage state |
