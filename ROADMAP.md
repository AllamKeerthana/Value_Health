# Roadmap

Goal: a fresh clone runs with one command, decides claims with the right rule, and reports
accuracy on a sealed test set against a baseline. Code freeze 18:00.

## Next steps
| # | Task | Done when |
|---|---|---|
| 1 | Re-measure the LLM reader with enough quota (paid tier or a local model) | It does not lower dev accuracy or approve wrongly; otherwise it stays off |
| 2 | A fresh batch C of hand-written bills the author has not seen | Clean final score reported |
| 3 | Hand-check dev and test labels | Noted in DATA.md |
| 4 | Kickoff rules and data-layer change | New claims added, re-evaluated |
| 5 | AI_USAGE.md added, fresh-clone run | Final push before 18:00 |

If behind: drop the deployed URL. Never drop evaluation, query plans or docs.

## Requirement checklist
| Requirement (brief) | Status |
|---|---|
| Extract vendor, date, amount, category, GST; store each claim | Built; LLM reader off until re-measured |
| Claim, bill and decision tables with keys and CHECKs | Built |
| Rule number and reason on every decision, audit row | Built |
| Daily meal cap computed in SQL | Built (`SUM`) |
| Duplicate bills blocked by unique index, conflict handled | Built |
| Decision and audit in one transaction | Built |
| Numbered policy (about 2 pages) | Built |
| Input validation, parameterised SQL, decision logging | Built |
| `.env.example`, pinned dependencies, one-command run | Built |
| `/health`, `/version`, OpenAPI | Built |
| Rule tests and API smoke test | Built |
| ~100 claims, dev labels, test split | Built: 120 claims; labels not yet reviewed by hand |
| 50,000-row history, seeded, one-command load | Built |
| Query plans before and after | Built |
| Evaluation against baselines, error analysis (dev) | Built |
| `docs/`, DATA.md | Built; update after each change |
| CI workflow | Passing on GitHub |
| Split committed before tuning | Done |
| Extraction tuning on dev, sealed test predictions | Done |
| Hand-written challenge bills, reported separately | Done (batches A and B); batch C would make a clean score |
| Kickoff rules and data-layer change | At kickoff |
| README "who built what" | Done |
| AI_USAGE.md | To add before submission |
| Stretch: partitioning, web form | Built |
| Stretch: policy retrieval, deployed URL | If time |
