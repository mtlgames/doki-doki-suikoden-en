# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | Keep or drop suffixes, family or given name first | The owner chose hyphenated honorifics and Western order, given name first. |
| D2 | 2026-12-28 | Romanization | Official English, earlier fan patch, Hepburn | Follow the owner's priority in that order. Omit macrons for Hepburn. |
| D3 | 2026-12-28 | Credits | Japanese or English | The owner wants English credits. |
| D4 | 2026-12-28 | Abbreviations | Adjust layout or shorten terms | Use the skill default to preserve full names and terms. Flag unavoidable abbreviations. |
| D5 | 2026-12-28 | Graphics | Translate all or retain selected art | Translate all graphics text. The owner's sole exception is the Japanese logo if no official English version exists. |
| D6 | 2026-12-28 | Specs and plans | Review or pre-approve | Pre-approved for unattended work. Complete one phase per run and push to main. Stop at the verified local zip. |
| D7 | 2026-12-28 | Starting saves | Existing saves or cold boots | None supplied. Build the scene tool from cold boot for reproducible QA. |
| D8 | 2026-12-28 | Independent reviews | Default reviewer or harness selection | The harness selects `antigravity:gemini-helium-high` via `review_agent.py`. Follow its current selection on later runs. |
| D9 | 2026-12-28 | Publication | Keep v1.0 local or publish | The owner asked to publish v1.0 and then clean up. The repository goes public with the verified ZIP. Replaces the local-only stop in D6. |
