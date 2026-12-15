# Data model

PostgreSQL 16. Schema: [`db/schema.sql`](../db/schema.sql).

```
claims 1 --- 0..1 bills
claims 1 --- 1    decisions
```

- `claims`: the submission, including the raw form as JSONB. Incomplete claims are kept.
- `bills`: only claims with all fields. `employee_id` is copied here so the daily total needs no join.
- `decisions`: audit record with rule number, reason and time.

## Indexes
| Index | Columns | Query | Measured on 50,000 rows |
|---|---|---|---|
| `uq_bills_identity` (unique, `WHERE status <> 'needs_more_info'`) | vendor, bill_no, bill_date, amount | R2 | 1.91 ms to 0.05 ms |
| `ix_bills_emp_date` | employee_id, bill_date | R3 | 9.42 ms to 0.08 ms |

Full plans: [query_plans.md](query_plans.md). Timings are from one laptop run.
Primary keys and `UNIQUE (claim_id)` are constraints; no query above depends on them.

## Partitioning at 50 million rows (design only, not implemented)
Range-partition `bills` by month on `bill_date`.
- Faster: R2 and R3 both filter on `bill_date`, so only one partition is read. Old months can be detached.
- Slower: lookups by `employee_id` or `claim_id` alone would touch every partition.
- Cost: unique constraints must include `bill_date`. `uq_bills_identity` already does;
  the primary key and `UNIQUE (claim_id)` would have to change.
