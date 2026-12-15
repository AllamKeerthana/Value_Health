# Kickoff playbook (practice run, branch `practice-kickoff`, not on main)

Rehearsed with two invented rules: R8 (weekend bill needs a manager note) and R9 (monthly cap per
employee). Result: dev, test and the new kickoff claims 100%; 49 tests and the harness pass.

## Steps for a new rule
1. `policy/policy.yaml`: add the rule and its numbers. `policy/POLICY.md`: add the table row.
2. `app/rules.py`: one function, then add it to `CHECKS` (order matters: rejections first).
3. A rule that needs a total from the database: add the SQL to `app/db.py`, pass the value
   through `service.decide_claim` into `evaluate`.
4. `tests/test_rules.py`: a test for each outcome, including the exact boundary.

## Steps for a new stored field
1. Add `Optional` field to `Claim` in `app/models.py`.
2. `db/schema.sql`: add the column. `db/migrations/NNN_name.sql`: `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`
   so a database that already has data keeps working (tested on 50,000 rows: all kept, column added).
3. `app/db.py`: add it to `insert_claim`.

## Steps for new claims
1. A small generator like `scripts/generate_kickoff.py`; it must not change the seeded generator,
   or the sealed sets would change. Add the split name to `scripts/evaluate.py`.
2. Re-run the dev and test sets. A rule can change old labels (R8 changed 27 dev and 8 test claims).
   Check each difference is the new rule, then fix the *data* (here `scripts/add_weekend_notes.py`),
   never the rule to fit the data. Document it in DATA.md.
3. Tell the second member to re-check hand-written bills against the new rule
   (three bills dated 5 and 6 December were weekends). The challenge template needs a
   `manager_note` line for this.

## Then
`docker compose run --rm tools python -m scripts.harness`, `python -m scripts.query_plans`
(the new query used `ix_bills_emp_date` and one monthly partition: no new index), update
README, DATA.md, docs/evaluation.md, docs/data-model.md, commit and push before 18:00.
