# Expense Claim Checker (Track A)

Reads an expense bill, checks it against a [numbered policy](policy/POLICY.md) and returns
`approve | reject | needs_more_info` with the rule number and a one-line reason.
Plan and status: [ROADMAP.md](ROADMAP.md). Open work: [TASKS.md](TASKS.md).

## Run
```bash
cp .env.example .env          # set a password in both places
GIT_SHA=$(git rev-parse --short HEAD) docker compose up --build   # web form: http://localhost:8000   API docs: /docs
```
Then, in a second terminal (or add `-d` above):
```bash
docker compose run --rm tools python -m scripts.load_history                    # 50,000 past claims
docker compose run --rm tools python -m pytest -p no:cacheprovider              # tests
docker compose run --rm tools python -m scripts.evaluate --split dev --errors   # accuracy
```
The schema loads only into an empty database. After editing `db/schema.sql`, run
`docker compose down -v` (deletes local data) and start again. More in the [runbook](docs/runbook.md).

## Results
| Method | Dev (80) | Test (40) |
|---|---|---|
| System | 100% | 100% |
| Keyword baseline | 40.0% | 37.5% |
| Majority baseline | 50.0% | 50.0% |

Decision accuracy. **100% does not mean it reads any bill**: dev and test come from our own
generator, so they use the same layouts. Untuned, the system scored 65.0% on dev.
Details in [evaluation](docs/evaluation.md).

On bills written by hand by a second team member (23 bills, [data/challenge](data/challenge)):

| Method | Batch A (used to fix the reader) | Batch B (run once, not fixed on) |
|---|---|---|
| System | 100% | **83.3%** |
| Keyword baseline | 27.3% | 33.3% |
| Majority baseline | 36.4% | 58.3% |

Batch B is the closest figure to real use, but I read it before fixing, so it is not fully blind.
No run approved a claim it should not have.

Re-score the committed test predictions:
```bash
docker compose run --rm tools python -m scripts.evaluate --split test --score-only
```

## Approach
1. **Extract** bill fields with patterns, optionally cross-checked by an LLM. A missing, ambiguous
   or disputed field is left empty, never guessed.
2. **Decide** with deterministic rules. Cross-claim rules (R2, R3) are answered by SQL.
3. **Record** claim, bill and decision in one transaction.

### Optional LLM reader
Set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` in `.env` (any OpenAI-compatible API). The model
only reads fields; it never decides. Its values must appear in the bill, and where it disagrees
with the patterns the system asks. Without a key, or if a call fails, patterns are used alone.
**Leave it off for now:** its one complete live run lowered dev accuracy and the re-run was cut short by a rate limit
([evaluation](docs/evaluation.md)).
All results above are patterns only.

## Layout
| Path | Role |
|---|---|
| `policy/` | `POLICY.md` (wording), `policy.yaml` (limits) |
| `app/extract.py` | Bill text to fields (patterns) |
| `app/llm.py` | Optional second reader and the agree-or-ask rule |
| `app/rules.py` | Rule checks, no DB |
| `app/db.py` | All SQL, parameterised |
| `app/service.py` | One claim end to end, one transaction |
| `app/main.py` | Web form, `/health`, `/version`, `/extract`, `/claims/decide` |
| `app/static/index.html` | Web form for checking a claim |
| `db/schema.sql` | Tables, constraints, indexes |
| `scripts/` | Data generator, split, history loader, evaluation, query plans |
| `tests/` | Rules, extraction, API smoke, database behaviour |

## Data model
PostgreSQL: the system needs a uniqueness guarantee, per-day sums and atomic audit writes.

| Table | Holds |
|---|---|
| `claims` | What was submitted, with the raw form as JSONB. Incomplete claims are kept. |
| `bills` | Complete bills only. |
| `decisions` | One audit row per claim: decision, rule, reason, time. |

| Index | Query it serves |
|---|---|
| `uq_bills_identity` (unique, partial) | R2 duplicate check, with or without the vendor |
| `ix_bills_emp_date` | R3 daily meal total |

`bills` is partitioned by month, so each query reads one month. On 50,000 rows the indexes then
take the three lookups from 0.3 to 0.7 ms down to 0.05 ms or less
([query plans](docs/query_plans.md)). Details: [data model](docs/data-model.md).

## Documentation
[Architecture](docs/architecture.md) · [Data model](docs/data-model.md) · [API](docs/api.md) ·
[Evaluation](docs/evaluation.md) · [Runbook](docs/runbook.md) · [Limitations](docs/limitations.md) ·
[DATA.md](DATA.md)

Main limitation: accuracy on bills from outside our generator is unmeasured.

## Who built what
- AllamKeerthana: pipeline, API and web form, database, policy, data, evaluation and docs.
- Dharaneesh448: hand-written challenge bills, `data/challenge/batch_a.txt` and `batch_b.txt`.
