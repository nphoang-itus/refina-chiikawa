# Feature specifications

Each file details one part of the release defined in [SPEC-en.md](../SPEC-en.md). SPEC-en wins when a feature file disagrees with it; fix the feature file in the same change. Feature files add detail (schemas, states, edge cases, tests) but never widen the scope in SPEC §2.

| ID | File | Covers | SPEC sections |
| --- | --- | --- | --- |
| F1 | [F1-home-and-session.md](F1-home-and-session.md) | Home screen, anonymous session, consent, reset, copy, layout, beginner glossary and walkthrough | §3.1, §5, §6, §7 |
| F2 | [F2-practice.md](F2-practice.md) | Fictional lesson scenarios, virtual budget maths, reason and reflection | §3.2, §5 |
| F3 | [F3-text-check.md](F3-text-check.md) | Text check screen, review/recheck API, report display, error states | §3.3, §4.4, §5 |
| F4 | [F4-verification-pipeline.md](F4-verification-pipeline.md) | Extraction, search, fetch, sentence selection, verdict, coverage | §4.1–§4.4 |
| F5 | [F5-persuasion-and-leaks.md](F5-persuasion-and-leaks.md) | Persuasion signals, purported leaks, consequence question | §4.5 |
| F6 | [F6-safety-and-budget.md](F6-safety-and-budget.md) | Idempotency, quotas, kill switch, recommendation filter, safe fetching, logging, retention | §5, §6, §7 |
| F7 | [F7-evaluation.md](F7-evaluation.md) | Mocked tests, live smoke, held-out evaluation, user testing report | §8, §9 |
| F8 | [F8-accounts-and-progress.md](F8-accounts-and-progress.md) | Guest and Google sign-in, stored progress, reason-storage consent, export, deletion, retention | §1, §2, §3.1, §5, §6, §7 |
| F9 | [F9-lessons-quiz-and-mastery.md](F9-lessons-quiz-and-mastery.md) | Learning path, topics, AI lesson, authored quiz, mastery and suggestion | §1, §3.2, §5, §7, §8 |
| F10 | [F10-real-event-library.md](F10-real-event-library.md) | Reviewed real events with cited sources and official session prices, fictional events of the path, order simulation and order levels, event tool, event screen | §1, §2, §3.2, §5, §7, §8, §9 |
| F11 | [F11-generated-scenarios.md](F11-generated-scenarios.md) | AI-written fictional practice scenarios for topics still being learned, with code checks | §1, §2, §3.2, §5, §7, §8 |

## Shared conventions

- **Copy:** every user-facing string lives in the single Vietnamese copy file. Feature files name copy keys in `snake.case`; the exact Vietnamese text in SPEC §7 and in these files is normative.
- **Config:** every number marked *(config)* is a default read from configuration, never a constant in code.
- **LLM tasks:** each task has a versioned prompt and a JSON output schema. Code validates every output before use. Tasks: `extract`, `evidence`, `explain` (F4), `reflect` (F2), `lesson` (F9) and `scenario` (F11).
- **Eligible provider:** any LLM call carrying user text, a practice reason or a derived claim uses only a provider configured with `trains_on_input: false` (SPEC §4.1).
- **Errors:** API errors use `{ "error": { "code": "...", "message_key": "..." } }`; `message_key` points into the copy file. Every state-changing endpoint can also return `400 idempotency_key_required` (F6), `401 no_session` (F1) and `403 origin_rejected` (F1).
- **Span matching:** whenever an LLM returns a quoted span (claims, signals, reflection, lesson), code locates it in the source text instead of trusting it. Both strings are compared after NFC, removing Vietnamese tone and vowel marks (`đ` → `d`), lowercasing and collapsing whitespace; the first match is mapped back to the original character offsets, and the **original substring** of the input is stored and displayed. No match means the item is invalid.
- **Current date:** prompts that interpret time (`extract`, `evidence`) receive today's date in Vietnam time.
- **Time:** stored in UTC ISO 8601; shown in Vietnam time (GMT+7) as `HH:mm dd/MM/yyyy`.
