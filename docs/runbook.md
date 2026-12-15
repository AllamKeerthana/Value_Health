# Runbook

## Setup
```bash
cp .env.example .env                                  # set a password
GIT_SHA=$(git rev-parse --short HEAD) docker compose up -d --build
docker compose run --rm tools python -m scripts.load_history
```
PowerShell: `$env:GIT_SHA = git rev-parse --short HEAD; docker compose up -d --build`

## Tasks
| Task | Command |
|---|---|
| Tests | `docker compose run --rm tools python -m pytest -p no:cacheprovider` |
| All checks (lint, tests, dev accuracy, stress) | `docker compose run --rm tools python -m scripts.harness` |
| Hand-written bills | `docker compose run --rm tools python -m scripts.challenge data/challenge/batch_a.txt` |
| Evaluate | `docker compose run --rm tools python -m scripts.evaluate --split dev` |
| Query plans | `docker compose run --rm tools python -m scripts.query_plans` |
| Logs | `docker compose logs -f app` |
| Audit a claim | `docker compose exec db psql -U claims -d claims -c "select * from decisions where claim_id = 1"` |
| Reset (deletes data) | `docker compose down -v` |

## Changing the schema on a database that has data
Apply `db/migrations/*.sql` in order: `docker compose exec -T db psql -U claims -d claims < db/migrations/001_manager_note.sql`

## Problems
| Symptom | Cause and fix |
|---|---|
| `port is already allocated` | Set `DB_PORT` in `.env`, or stop whatever uses port 8000 |
| 503 from `/claims/decide` | Database is down: `docker compose ps`, then the logs |
| Column or table errors after a schema change | The schema loads only into an empty volume: reset |
| `second reader unavailable` in logs | LLM call failed; check key, URL and model. Patterns were used |
| `/version` shows `unknown` | `GIT_SHA` was not set when starting |
