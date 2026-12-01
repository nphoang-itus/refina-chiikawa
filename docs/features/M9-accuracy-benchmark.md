> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M9 – Accuracy benchmark

**Priority:** Must · **Depends on:** M1 pipeline

## Purpose

Measure how often the verification agent reaches the right verdict on claims the team labelled by hand, report the score x/N, and decide which models may serve which tasks.

## Dataset

`benchmark/claims.jsonl`, one claim per line:

```json
{
  "id": "b001",
  "claim": "Công ty X công bố lợi nhuận sau thuế quý gần nhất tăng so với cùng kỳ",
  "time_scope": "current | historical",
  "expected": "Confirmed | Refuted | Conflicting | Not enough evidence",
  "category": "disclosure | earnings | corporate_event | real_rumor | unannounced_event | fictional_rumor | license | stale_news | conflicting",
  "truth_source": "URL of the official source used to label it",
  "labelled_on": "YYYY-MM-DD",
  "notes": "why this label"
}
```

| Rule | Detail |
| --- | --- |
| Size | 30–50 claims |
| Balance | At least 8 each of Confirmed, Refuted, Not enough evidence; at least 3 Conflicting if real cases can be found |
| Refuted claims | Real rumors that the company or regulator officially denied (`real_rumor`, as many as can be found), topped up with real facts with one detail changed (number, direction, date) |
| Not enough evidence | Mostly real listed companies with events that were never announced (`unannounced_event`). At most a third may use invented companies (`fictional_rumor`), because those are too easy |
| License claims | At least 4 `license` claims: real licensed organisations (Confirmed) and invented funds (Not enough evidence), matching the M1 license check |
| Internal only | Claims about real companies that are false or unannounced are used only inside the benchmark; never shown in the product, slides or video |
| Labels fixed first | The labelled set is committed to git before the first run. Later label changes need a note in `notes` and their own commit, so the history shows labels were not fitted to results |
| Labelling | Two team members label independently; disagreements are discussed and noted |
| Freshness | Staleness is measured from the run date, so labels on `current` claims are re-checked before each run used for the slides |

## Runner

`python -m benchmark.run [--model-override task=model ...] [--fresh]`

- Each claim runs through `decompose` (to get its queries; if it returns more than one Fact, the first is used and logged), then steps 2–5 of the pipeline.
- Data sensitivity: *public*.
- Always uses the **development** pools (account B) and the development search key.
- By default the search cache and LLM response cache are on, so reruns after a prompt or threshold change spend little or nothing. `--fresh` bypasses the claim and search caches (a fresh run costs about 3 searches per claim).
- Concurrency: 3 claims at a time.

## Output

`benchmark/results/<run-id>/`:

| File | Content |
| --- | --- |
| `summary.json` | Accuracy x/N and %, per-class precision/recall, confusion matrix, median time per claim, pools and models used, config and prompt versions |
| `results.jsonl` | Per claim: expected, actual, evidence counts by tier, time, models |
| `failures.md` | Each wrong claim with expected vs actual, evidence found, and a blank "cause / fix" line for the team |

## Model clearance

- A model is cleared for the `evidence` task when benchmark accuracy with it is ≥ `min_accuracy` (70%) and no more than 5 points below the best model tested.
- `decompose`, `findings`, `explain`, `bias` and `fraud` are checked on a fixed set of 10 inputs each in `benchmark/tasks/`, reviewed by a team member (pass/fail per output). The `decompose` set includes inputs that name a fund or investment company (a `license` claim is expected) and inputs that name none.
- Cleared models are listed in `config/models.yaml` with a comment naming the run id.

## Tuning

Allowed knobs: verdict thresholds, staleness windows, similarity threshold, domain list, prompts. Each change is a new run. The score reported comes from the final configuration, together with its failure cases.

## Time to verify

The runner's median time per claim, plus a manual baseline (a team member verifying 5 claims by hand, timed), gives the "time to verify" metric.

## Acceptance tests

- [ ] 30–50 labelled claims with truth sources, meeting the balance and category rules above.
- [ ] The commit adding `claims.jsonl` comes before the first run's results commit.
- [ ] One command produces `summary.json` with x/N and the confusion matrix.
- [ ] A rerun with no changes makes no new search calls.
- [ ] The final score is reported in the slides and README together with per-class recall, the confusion matrix and the failure cases, never as x/N alone.
