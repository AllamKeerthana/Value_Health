# Roadmap

Goal: a fresh clone runs with one command, decides claims with the right rule, and reports
accuracy on a sealed test set against a baseline. Code freeze 18:00.

## Owners
| Owner | Area |
|---|---|
| M1 | Data and database: generators, load, indexes, query plans, DATA.md |
| M2 | Extraction and API: parser, endpoints, Docker, CI, deploy |
| M3 | Policy and evaluation: labels, sealed split, baseline, error analysis |

Each member commits their own area from their own GitHub account and can explain it.

## Milestones
| # | By | Owner | Deliverable | Done when |
|---|---|---|---|---|
| M0 | 10:15 | all | Repo from the organisers' starter template; skeleton moved in | Link submitted; `docker compose up` works on all 3 laptops |
| M1 | 12:00 | M1, M3 | Seeded generators: ~100 claims (bill text + form), 50,000 history rows. Dev labels. **Sealed test set (30+) labelled and committed** | Split script and seed are in git before any tuning |
| M2 | 13:30 | M2, M3 | Levels 1 and 2 verified on generated data; kickoff rules and data change added | Every dev claim yields a decision, rule and audit row |
| M3 | 15:00 | M3 | Evaluation script and baseline; dev accuracy; fix errors **on dev only** | One command prints accuracy for system and baseline |
| M4 | 15:45 | M1 | `EXPLAIN ANALYZE` before/after on 50,000 rows | Each kept index appears in a plan; unused ones dropped |
| M5 | 16:30 | M3, M2 | Sealed predictions, run once; CI workflow | Predictions file in the template format |
| M6 | 17:30 | all | `docs/`, DATA.md, finish AI_USAGE.md, README results | Every statement checked against the code |
| M7 | 17:55 | all | Fresh clone, one-command run, final push | No new features after 17:30 |

If behind: drop the deployed URL, then partitioning, then the LLM fallback. Never drop the
sealed split, evaluation, query plans or docs.

## Requirement checklist
| Requirement (brief) | Status |
|---|---|
| Extract vendor, date, amount, category, GST; store each claim | Built, regex only |
| Claim, bill and decision tables with keys and CHECKs | Built |
| Rule number and reason on every decision, audit row | Built |
| Daily meal cap computed in SQL | Built (`SUM`) |
| Duplicate bills blocked by unique index, conflict handled | Built |
| Decision and audit in one transaction | Built |
| Numbered policy (about 2 pages) | Drafted, team to review |
| Input validation, parameterised SQL, decision logging | Built |
| `.env.example`, pinned dependencies, one-command run | Built |
| `/health`, `/version`, OpenAPI | Built |
| Rule tests and API smoke test | Built |
| ~100 claims, dev labels, test split | Built: 120 claims; labels not yet reviewed by hand |
| 50,000-row history, seeded, one-command load | Built |
| Query plans before and after | Built |
| Evaluation against baselines, error analysis (dev) | Built |
| `docs/`, DATA.md | Built; update after each change |
| CI workflow | Written, not yet run on GitHub |
| Split committed before tuning | Done |
| Extraction tuning on dev, sealed test predictions | Done |
| Hand-written challenge bills, reported separately | Next, by a teammate who has not read the generator |
| Kickoff rules and data-layer change | At kickoff |
| README "who built what", AI_USAGE.md | Team to complete |
| Stretch: LLM fallback, policy retrieval, partitioning, deployed URL | If time |

## Open decisions
- **LLM use.** The track is labelled LLM / RAG. Planned: a free-tier LLM only for bills the
  regex cannot parse, and full-text retrieval of policy rules for reason wording. Rules and
  SQL still make every decision.
- **Baseline.** Proposed: a keyword-only checker with no cross-claim rules.
