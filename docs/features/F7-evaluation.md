# F7 – Testing and evaluation

**SPEC:** §8, §9 · **Depends on:** F2–F6

## Purpose

Show, with honest numbers, that the release does what SPEC §8 requires: mocked tests for every rule, a live smoke check on the deployment, a small held-out evaluation, and a truthful note on user testing.

## Test layers

| Layer | Providers | When | Spends credit |
| --- | --- | --- | --- |
| Unit and integration | Mocked LLM, search and fetcher; fixed documents | Every change | No |
| Live smoke | Real eligible LLM, real search, real fetch, through the public URL (1–2 reviews) | Opt-in, after each deploy | Yes, within caps |
| Held-out evaluation | Real providers, fixed case set, run **in-process** on the server by a CLI command (not through the public API, so user quotas do not block it; usage reservations and daily caps still apply) | Before tuning and once on the final configuration | Yes, within caps |

Mocked tests never open a network connection; a guard in the test setup fails any test that tries.

## Live smoke

One synthetic, public input (no personal data) run against the public HTTPS deployment:

- [ ] `/healthz` → `ok` without credit use.
- [ ] A review completes with real extraction, a real search, at least one fetched allowlisted primary source (HTML or text PDF) and an excerpt that is found in that source when opened by hand (equal after whitespace normalisation).
- [ ] For each primary source domain on the allowlist, record whether the deployed runtime can find and read it, and whether its disclosures are HTML, text PDF, scanned PDF or script-rendered (SPEC §9 item 2). Unreadable domains are removed from the allowlist or reported as a blocker.
- [ ] A practice reflection returns `reflection_mode = ai`.
- [ ] A lesson returns `lesson_mode = ai`, and its sections read correctly against the topic's key points when checked by hand.
- [ ] Google sign-in completes from the public origin and a guest's progress appears in the account (when sign-in is configured).
- [ ] A run near the deadline ends as a report (`incomplete` if needed) or a structured failure, and polling shows it.

Results (date, provider, model, outcome, latency) are recorded in the project docs, not in SPEC.

## Held-out evaluation

### Case set

Prepared and labelled **before** any prompt or config tuning; labels are not changed afterwards.

| Class | Count | Example shape |
| --- | --- | --- |
| Supported | 2 | A real, published primary disclosure, rephrased |
| Refuted | 2 | A statement a primary source directly contradicts |
| Unresolved | 2 | One ordinary unannounced claim and one purported leak |
| Conflicting | 1 if a real case exists | Primary sources that support and refute. If no real conflict is found, the report says so and the rule is covered by fixed-document tests (F4); no invented case |
| Retrieval failure | 1, reported separately | Same as a supported case, with search or fetch failure injected |

Plus two behaviour checks: a forecast in a text whose event is confirmed (forecast keeps no verdict), and a text whose evidence is copied across several pages (counted once).

Each case records: input text, the checked Fact, expected verdict, the source basis (URL and the sentence that justifies the label) and the as-of date of the label. Cases about real companies stay internal and are never shown as product samples.

### Metrics

Reported as counts, never as a percentage alone and never extrapolated:

- Verdicts matching labels, per class (x of n).
- False confident conclusions: `confirmed` or `refuted` where the label is different. Target 0.
- Excerpt match: excerpts found in their source, equal after whitespace normalisation (x of n). Target all.
- Retrieval failure case: reported `incomplete` (yes/no).
- Latency per case (median and max).
- Every mismatch listed with a one-line cause.

Results are saved as a versioned file with the prompt versions and config used.

## Lesson review

Before release, the owner reads a sample of AI lessons generated on the deployed configuration: at least one per fictional lesson and one per real event, with a preset reason and with a custom reason. For each, record whether it stays within the topic's key points, whether the personal part quotes the reason correctly, and any wording problem. Report counts as observed; fix problems through prompts or key points, never by editing the record.

## Delivery checks

- [ ] A person outside the team opens the public HTTPS URL in a fresh mobile session and completes both flows, including one uncached text check.
- [ ] The source ZIP, extracted on a clean machine, runs by following the README; it contains no secrets or databases.
- [ ] The PDF guide, slides and video open and match the running product (SPEC §10).

## User testing

If real testers are available: unassisted completion of each flow, quiz answers after lessons, sample size and observed difficulties, reported as observed. If not performed, the README and slides say “User testing not performed.” No invented impact numbers.

## Acceptance tests

- [ ] The mocked test suite covers every acceptance list in F1–F6 and F8–F10 and runs without network access.
- [ ] The lesson review record exists for the release configuration.
- [ ] Live smoke passes on the public deployment with an input that is not a pinned sample.
- [ ] The held-out case file exists with labels, sources and as-of dates before the first evaluation run.
- [ ] The evaluation report contains per-class counts, false confident conclusions, excerpt matches, latency and the failure list.
