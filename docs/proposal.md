# FinMirror – Final Proposal for MoMo Tech Contest 2026

Nov 30, 2026 · @Phuc Hoang Nguyen

## Summary

We are building **FinMirror**: an AI assistant that researches and verifies information on the user's behalf, including rumors, investment invitations, facts about a stock, and the reasons behind an order they are about to place. Young first-time investors place an order only once the information is verified and they can act with confidence. The product covers two contest topics: AI Assistant and Anti-Fraud.

| Item | Decision |
| --- | --- |
| Product name | FinMirror (working name, to be replaced once the team picks a brand) |
| One-liner | Paste a ticker or a rumor: the AI searches, reads, cross-checks sources and returns a verdict with evidence |
| Contest topics | AI Assistant (financial assistant) and Anti-Fraud (rumor and investment-invitation checks), both primary |
| Target users | Students and young professionals aged 18–30 who have not invested yet or have just started |
| Data scope | Any stock listed in Vietnam and any text the user pastes, researched live on the web; orders use virtual money |
| Format | Responsive web app; 5 judge accounts with preloaded data and a reset button |
| Core value | Trade with confidence because the information is verified: enter a ticker or rumor → AI verifies → place order → Mirror verifies the reasons → catch-up lesson → decide again |
| Out of scope | No buy/sell recommendations or price targets, no real money, no crypto, no screenshot uploads (to avoid third-party personal data) |

Submission deadline: 23:59 on 03/12/2026. Final round: 11/12/2026.

## Problem and insight

New investors do not lack information; they lack the time and skill to verify it before putting money in. The whole product is built around that insight.

| Pain point | What it looks like | How FinMirror handles it |
| --- | --- | --- |
| Lack of knowledge, no idea where to start or how to judge risk | Scattered learning, no idea where their gaps are | Level check so explanations match what they understand; catch-up lessons aimed at the gap just exposed |
| Too much news, hard jargon, facts mixed with opinions | Finish reading the news and still do not know what is true | The AI researches, gathers sources, splits Fact / Opinion / Forecast, ranks each source by trust tier |
| Investing on rumors and emotion | Buying because “someone said so”, with neither time nor skill to check | The AI verifies rumors for the user and flags fraud signals; Mirror verifies the reasons behind every order |
| Learning, analysis and trading live in separate tools | No single path to build investing skill | One loop, saved as a progress journey |

Verifying a rumor yourself means finding official disclosures, comparing several outlets and telling old news from new. New investors usually skip this step. Chatbots with web search answer when asked, but they have no transparent verification method and are not built into the moment a decision is made.

## Solution

FinMirror is a six-step loop in which the AI researches and verifies on the user's behalf wherever information is needed. This matches the brief's definition of an AI Assistant: it understands the user's needs and acts on their behalf, saving them time.

&#91;embedded content: FinMirror loop · 6 steps, 1 hold point\]

The user enters a ticker, or pastes a rumor or investment invitation. The AI finds sources, reads them, cross-checks and returns a verification report. When an order is placed, its reasons are verified automatically; if a key claim lacks evidence, the order is held so the user can take a catch-up lesson and verify more before trying again.

**What the AI does for the user:**

- Builds the list of things to verify for a ticker or a rumor.
- Searches the web, official sources first, then fetches and reads each page.
- Cross-checks evidence and spots stale news, articles quoting each other, and conflicts between sources.
- Reaches a verdict with transparent rules, with evidence and suggestions for what to check next.
- Flags fraud signals in messages and investment invitations.
- Holds orders whose reasons lack evidence and assigns a catch-up lesson.

**Extension for fintech teams (slides only, not built):** rumors and invitations flagged by users are aggregated into a rumor and investment-fraud radar for a fintech company's operations, anti-fraud or compliance teams. This is the link to the brief's “AI changes how fintech teams work”.

## Feature list

The scope has 9 Must features built around one verification agent shared by rumor checks, ticker profiles and order reasons. Each feature has a definition of done the whole team can test against.

| ID | Feature | Priority | What the AI does for the user | Definition of done |
| --- | --- | --- | --- | --- |
| M1 | Rumor and investment-invitation verification agent | Must | Takes pasted text; splits it into claims, searches the web, reads pages, cross-checks, and returns a rule-based verdict (Confirmed / Refuted / Conflicting / Not enough evidence) with evidence and a confidence level | Works on any text, no fixed ticker list; every verdict has a link, publish date and an excerpt that matches the fetched page word for word; shows live progress for each step |
| M2 | Ticker verification profile | Must | User enters any ticker; the AI builds a standard question set (latest disclosure, latest earnings, corporate events, exchange warnings, rumors in circulation), researches it, summarizes at the user's level, labels Fact / Opinion / Forecast | Report has an “Enough information yet?” section and a “Suggested next checks” section; no buy/sell recommendation anywhere |
| M3 | Fraud signal check | Must | Always runs alongside M1, even when no source is found: guaranteed returns, pressure to act fast, closed groups, transfers to personal accounts, impersonating an organization | Every pasted text gets a result; each signal points to the sentence it was found in |
| M4 | Simulated trading and Decision Mirror | Must | The order's reasons are split into claims and sent through the verification agent; rules in code decide hold or record; cognitive biases are tagged | Same reasons give the same result (temperature 0, JSON schema, fixed rules); the label after a check is “Reasoning checked”, never “approved” or “good” |
| M5 | Catch-up lessons | Must | Assigns a short lesson and a 3-question quiz for the bias or gap Mirror just found | Every bias in the catalog has at least 1 lesson |
| M6 | Level check | Must | A few scenario questions so the AI explains verification reports at the right level | Changing the level changes the explanation |
| M7 | Journey and progress | Must | Stores every check and decision, computes the share of evidence-backed claims per order | At least 2 decisions can be compared on one screen |
| M8 | Judge-ready setup | Must | Not applicable | 5 accounts judge1–judge5 with preloaded data and a reset button; 3 sample inputs in the 1-page guide; always-on hosting; cost and request limits |
| M9 | Accuracy benchmark | Must | Not applicable | 30–50 claims with ground-truth labels written by the team; the score x/N goes on a slide |
| S1 | Proactive alerts | Should | Re-verifies tickers in the simulated portfolio on a schedule and alerts when new news challenges the reasons for an open position | Shown in the demo with at least 1 case |
| S2 | Q&A with citations | Should | Answers questions about a ticker using only sources the agent has verified | Every answer has a source link |
| W1 | Real-money trading through a broker | Won't | Roadmap slide only | Not built |
| W2 | Full Duolingo-style learning path | Won't | Replaced by M5 and M6 | Not built |
| W3 | Screenshot uploads | Won't | Avoids third-party personal data | Not built |
| W4 | Crypto, native mobile app, experienced-investor segment | Won't | Out of scope this round | Not built |

## AI role and verification method

AI is the core of the product: the verification agent searches, reads and cross-checks sources on its own, then rules in code produce the verdict. The method builds on [SAFE by Google DeepMind](https://arxiv.org/abs/2403.18802): break content into individual claims, then check each claim through multi-step search and reasoning about whether the results support it. FinMirror adds three things for the Vietnamese finance context: source tiers, freshness checks, and rule-based verdicts instead of letting the LLM decide.

**6-step verification process (shared by M1, M2 and Mirror):**

1. Decompose: split the content into checkable claims and label each Fact / Opinion / Forecast. Opinions and forecasts are labelled, not verified as facts. When the input is a ticker, use the M2 standard question set.
2. Plan queries: generate 2–3 Vietnamese queries per claim (ticker, company name, event), run them first against tier 1–2 domains, then the open web.
3. Search and read: call a search API with domain filtering, fetch the pages, extract the relevant excerpt and publish date. Pages that need JavaScript go through a cloud browser.
4. Cross-check: for each excerpt the LLM decides Supports / Refutes / Unrelated. The excerpt must match the fetched page word for word or it is dropped. Several articles quoting one origin count as one source. News that is stale relative to the event is down-weighted.
5. Verdict by rules in code (table below), with a confidence level.
6. Report: verdict per claim, evidence (link, publish date, source tier), an “Enough information yet?” section and “Suggested next checks” naming the sources still missing.

**Verdict rules per claim** (initial thresholds, tuned after running the M9 benchmark):

| Verdict | Condition |
| --- | --- |
| Confirmed | At least 1 tier-1 source supports it, or at least 2 independent tier-2 sources support it; and no tier 1–2 source refutes it |
| Refuted | A tier-1 source refutes it, or at least 2 independent tier-2 sources refute it |
| Conflicting | Tier 1–2 sources both support and refute it |
| Not enough evidence | Only tier-3 sources, or no relevant source found |

**Source trust tiers** (a domain list curated by the team, never scored by the LLM):

| Tier | Source type | How it is used |
| --- | --- | --- |
| Tier 1 | State Securities Commission, HOSE, HNX, the company's own disclosure and investor-relations pages | Enough to confirm or refute a claim |
| Tier 2 | Mainstream press, broker research reports | Counts as evidence for facts; opinions are shown only as Opinion |
| Tier 3 | Forums, social media, forwarded messages, sites of unclear origin | Never enough to count as evidence |

**Decision Mirror reuses the same agent:** the order's reasons are split into claims (LLM at temperature 0, JSON schema, 1–2 calls), and each claim runs through the verification process (using the cache if it was just checked). Rules in code hold the order when a key claim is Not enough evidence, Refuted or Conflicting, or when the order size exceeds the team's virtual-capital threshold. Mirror then tags biases from a fixed catalog (FOMO, rumor-driven, herd behavior, price anchoring, over-concentration) and assigns a catch-up lesson.

**Latency:** the UI shows each step live (searching, reading, cross-checking) so users see the agent working. Results are cached per claim and per ticker for a few hours and shared across all users.

**Why not just ask a chatbot with web search:**

- **Transparent method:** users see each claim, each source, each step and the rule behind the verdict.
- **Controlled sources:** tiers come from a domain list; tier 3 never counts as evidence.
- **No fabrication:** every excerpt must match the fetched page word for word.
- **Built into the decision:** verification runs automatically when an order is placed, without waiting for a question.
- **Measurable:** structured verdicts, accuracy measured on the M9 benchmark.

## Data, legal and guardrails

The organizers provide no MoMo API, SDK or sandbox. FinMirror gets its information by researching the web live, and every source is declared in the README.

| Data | Approach | Notes |
| --- | --- | --- |
| Search results and web pages | A search API with domain filtering, e.g. [Tavily](https://help.tavily.com/articles/9712346824-controlling-search-results-with-include-and-exclude-domains) (include\_domains / exclude\_domains), or [AgentCore Web Search and Browser](https://aws.amazon.com/cn/blogs/china/leveraging-amazon-bedrock-agentcore-quick-en/) if the team has AWS resources | Store only short excerpts, links and publish dates; never store or display full articles; respect each site's terms |
| Stock prices for the simulator | A public source whose terms allow it; if unsure, simulated prices clearly labelled | Prices serve the simulation only and are not shown as official data |
| Sample rumors for the demo | Written by the team, tied to a fictional company or labelled “SIMULATED RUMOR” in the UI and video | Never invent rumors, even positive ones, about real companies |
| User data | Email, level profile, verification and simulated-order history | The consent screen states what is sent to the LLM provider and search API; no screenshot uploads |

**Legal guardrails:** in Vietnam, securities investment advice is a licensed activity. FinMirror therefore:

- Never says buy, sell, or gives a price target. Reports only state how far the information has been verified and what is still missing.
- “Enough information” means the claims have sources, not that the order should be placed; the UI says so explicitly.
- Has two layers of blocking: a system prompt that forbids recommendations, and an output filter that rejects recommendation-like answers.
- Shows a disclaimer on the order and verification screens.
- Uses virtual money only; real trading lives in the roadmap, through a licensed partner.

**Operations until 11/12:** cost and request limits for the LLM and search API per account and IP, result caching, always-on hosting, alerts when cost or errors spike. Live research is a product feature; the source code, configuration and domain list stay unchanged after the deadline, and the README says so (Article 31.4).

## Proposed architecture

The architecture has one web app, one backend, one AI service that hosts the verification agent, and one PostgreSQL database shared by business data and the verification cache. There is no preloaded news store: the agent researches the web on demand.

&#91;embedded content: proposed architecture · 7 components\]

The AI service is the only place that calls the LLM and the search API, so guardrails, caching and cost limits live in one place.

| Component | Proposal | Notes |
| --- | --- | --- |
| Frontend | Next.js (React), deployed to hosting with a public link | Responsive; shows agent progress live |
| Backend and AI service | FastAPI (Python) to build the AI pipeline fast; Spring Boot if the team is stronger in Java | Pick by team strength |
| LLM | Amazon Bedrock if the team has AWS resources, or another LLM API | Temperature 0, output forced to a JSON schema; AI tools declared in the README |
| Web research | Search API with domain filtering ([Tavily](https://docs.tavily.com/documentation/api-reference/endpoint/search) or AgentCore Web Search); [AgentCore Browser](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool.html) for pages that need JavaScript | Tier 1–2 domain list lives in config and does not change after the deadline |
| Database and cache | PostgreSQL, with pgvector if similar claims need to be found in the cache | One database for business data and verification results |
| Operations | Error logs, cost limits, always-on hosting, daily link checks | The product must run until the end of 11/12 |

## Impact metrics, scale and business model

Impact is shown with two kinds of numbers: how accurate the verification agent is, and whether users make better-grounded decisions over time. Profit or loss on the simulated portfolio is not used as a measure.

| Metric | How it is measured | Where it shows |
| --- | --- | --- |
| Verification accuracy | Share of correct verdicts on the 30–50 labelled claims (M9) | Slide and README |
| Time to verify | Time for the agent to finish one report, compared with the team checking the same content by hand | Slide |
| Evidence-backed claims per order | Claims marked Confirmed divided by all claims in the order | Journey screen (M7) |
| Orders adjusted after a hold | Orders where the user rewrote the reasons, reduced size or cancelled after Mirror held them | Journey screen |
| Rumors and invitations flagged | Checks that returned Not enough evidence, Refuted or fraud signals | Verification screen (M1, M3) |
| User test results | 5–8 students try it; each verifies 1 rumor and places 2 orders | Results slide |

**Scale without costs growing with it:** verification results are cached per claim and per ticker, so a viral rumor is verified once for everyone; lessons are reused; only the Mirror step is personalized per order.

**Business model (hypothesis, for the slides):** B2B2C, embedding the verification layer in e-wallets and broker apps. Partners benefit because new investors get scammed less and drop out less, and operations teams get rumor-radar data.

**Roadmap (for the slides):**

1. Now: a web app that verifies any ticker and any text, usable right away before real-money decisions; orders use virtual money.
2. Next: a mini-app inside an e-wallet to reach young users; a rumor and investment-fraud radar for fintech operations, fraud and compliance teams.
3. Later: real trading through a licensed broker, with Mirror verifying the reasons before real orders.

## 3-minute demo script

The video follows Minh, 22, a final-year student who hands verification to FinMirror and places an order only once he has enough information. The rumor in the video is about a fictional company (ABC Corp) and carries a “SIMULATED RUMOR” label. The ticker profile uses a real ticker with real news, researched live. Voice-over lines can be recorded in Vietnamese; English is given here for the deck.

| Time | Screen | Action in the product | Voice-over |
| --- | --- | --- | --- |
| 0:00–0:12 | Group chat message | Show the message: “ABC Corp is about to be acquired, get in before Friday, 30% profit this week”, labelled SIMULATED RUMOR | “Minh just got this message. Checking it himself would take ages, so he hands it to FinMirror.” |
| 0:12–0:50 | Rumor verification (M1, M3) | Paste the message. Live progress: 2 claims extracted, tier 1–2 sources searched, pages read, evidence cross-checked. Result: both claims Not enough evidence, with the list of sources checked; 3 fraud signals (guaranteed return, pressure, closed group) | “FinMirror searches, reads and cross-checks on its own. No official source confirms it, and the message shows three fraud signals.” |
| 0:50–1:25 | Ticker profile (M2) | Minh types a real ticker he likes. The agent researches live and returns the report: latest disclosure, latest earnings, Fact / Opinion / Forecast labels, source tiers, “Enough information yet?” and “Suggested next checks” | “Any ticker, researched live. Minh knows what is sourced and what is only opinion.” |
| 1:25–2:10 | Order and Decision Mirror (M4) | Minh buys that ticker with 80% of his virtual capital. Reasons: one fact from the report, plus “the price will surely double next month”. Mirror verifies automatically: the fact is Confirmed, the other line is an unsupported Forecast, plus an over-concentration bias. The order is held with challenge questions | “The reasons behind an order are verified automatically too, before it executes.” |
| 2:10–2:30 | Catch-up lesson (M5) | Short lesson on telling facts from forecasts and on position size, 3-question quiz | “Whatever gap shows up, he learns exactly that, right when it matters.” |
| 2:30–2:50 | New order and Journey (M4, M7) | Minh rewrites his reasons around confirmed facts and lowers the size; Mirror shows “Reasoning checked”. The Journey screen compares the two decisions | “This time Minh trades on verified information, and that progress is measurable.” |
| 2:50–3:00 | Closing screen | Logo, product link, accuracy score on the M9 benchmark | “FinMirror verifies for you, so you can trade with confidence.” |

**Recording notes:** record the real product on the deployed link with a dedicated video account. The agent researches live, so results can vary between runs: record several takes and pick the clearest one, never fake a result. Trim waiting time but keep the progress view; zoom in on labels and sources; add subtitles; export MP4 no longer than 3:00, because anything beyond 3 minutes is not watched.

## Plan to the deadline and submission checklist

The team splits work by the feature list; the dates below are suggested milestones. Freeze features on the morning of 03/12 and submit a few hours before the 23:59 deadline. After the deadline, the source code, slides and the live product at the submitted link cannot change.

**30/11 (tonight)**

- [ ] Lock this proposal and assign roles
- [ ] Pick the stack, search API and LLM; create the repo and deploy an empty build to a real environment
- [ ] Write the tier 1–2 domain list and lock the price source for the simulator

**01/12**

- [ ] 6-step verification agent and verdict rules (M1), with live progress for each step
- [ ] Fraud signal check (M3) and ticker profile (M2)
- [ ] Simulator: virtual capital, orders, portfolio
- [ ] Start the slides in parallel

**02/12**

- [ ] Decision Mirror (M4), catch-up lessons (M5), level check (M6), Journey (M7)
- [ ] Guardrails, consent screen, 5 judge accounts and reset button (M8)
- [ ] Run the accuracy benchmark (M9) and tune rule thresholds
- [ ] Let 5–8 students try it and record the numbers
- [ ] Evening: record a draft video on the deployed build

**03/12**

- [ ] Morning: fix bugs, freeze features around 10:00
- [ ] Afternoon: re-record the video if needed, finish slides, README and the 1-page guide
- [ ] Submit through the “Nộp bài” button on the brief page (it opens a Google Form) before 20:00; check the product link and judge accounts from another machine

**Submission checklist (per the brief)**

- [ ] User guide, max 1 A4 page, PDF, with the product link, 5 test accounts and 3 sample inputs
- [ ] .zip of all source code; README with how to run, tech used, pre-existing assets, open-source libraries, AI tools used, search API, domain list, data sources and legal basis for using them
- [ ] Slides, max 10 pages, PDF; used in the final and cannot be edited after submission
- [ ] Video, max 3 minutes, MP4, recording the real running product
- [ ] Product runs reliably until the end of 11/12

**10-slide outline:** 1. Problem (Minh's story) · 2. Insight · 3. Solution: verification agent and loop · 4. Demo flow in screenshots · 5. Verification method, compared with chatbots · 6. Results: accuracy, time, user test · 7. Data and legal guardrails · 8. Impact, scale and business model · 9. Roadmap and rumor radar for fintech operations · 10. Team and closing.

**Still to decide tonight:** roles; stack; specific search API and LLM; price source; tier 1–2 domain list; whether the team is among the 200 teams given AWS resources.

## Expected judge questions

Answers must match the submitted product, because the final may only present what was submitted. The first four are the hardest.

| Question | Short answer |
| --- | --- |
| An AI assistant must act on the user's behalf. What does it actually do for them? | The agent builds the list of things to verify, searches, reads, cross-checks and reaches a verdict on its own; it verifies the reasons behind an order and holds orders that lack evidence. The user only makes the final call. |
| What if I paste a rumor about any ticker? | The agent researches any ticker live. If no source is found, the verdict is Not enough evidence, it lists the sources it checked, and the fraud check still runs. |
| How accurate is it, and on what set? | x/N correct on the M9 benchmark (fill in the real number after running it), with the failure cases and how they were handled. |
| Does “Reasoning checked” mean the AI approves the trade? | No. It only says the user's claims have sources; the UI states clearly that it is not a recommendation. |
| Is this unlicensed investment advice? | No. No buy/sell calls or price targets; reports only say how far the information is verified; two blocking layers and virtual money only. |
| How do you know the AI is not making things up? | Every excerpt must match the fetched page word for word; verdicts come from rules in code; tier-3 sources never count as evidence. |
| How is this different from a chatbot with web search? | Transparent method, tiered sources, word-for-word excerpt checks, built into the order flow, and measurable accuracy. |
| Outside the simulator, what is it useful for today? | Verifying rumors, investment invitations and ticker profiles works right away, before placing a real order in any app. |
| What if the user ignores the warning? | They can still place the order; the decision is theirs. It is recorded so they can review it when the outcome is known. |
| What does the AI cost at millions of users? | Verification results are cached per claim and per ticker and shared; a viral rumor is verified once. |
| Where does the news come from, and is it a copyright problem? | A search API; only short excerpts, links and publish dates are stored, never full articles; sources are declared in the README. |
| Who pays, and what does MoMo get? | Hypothesis: B2B2C through e-wallets and brokers. New investors get scammed less and drop out less, and operations teams get a rumor radar. |

## Sources

- [MoMo Tech Contest 2026 brief](https://techday.momo.vn/topic.html)
- [Official FAQ](https://techday.momo.vn/index.html#faq)
- MoMo Tech Contest rules, version 1.0 (13/11/2026)
- [Long-form factuality in large language models (SAFE), Google DeepMind](https://arxiv.org/abs/2403.18802)
- [Tavily: include and exclude domains](https://help.tavily.com/articles/9712346824-controlling-search-results-with-include-and-exclude-domains)
- [Amazon Bedrock AgentCore Browser](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool.html)
- [AgentCore Web Search and Browser](https://aws.amazon.com/cn/blogs/china/leveraging-amazon-bedrock-agentcore-quick-en/)
