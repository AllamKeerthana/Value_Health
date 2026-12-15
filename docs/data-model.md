# Data model

PostgreSQL 16. Schema: [`db/schema.sql`](../db/schema.sql).

```
claims 1 --- 0..1 bills
claims 1 --- 1    decisions
```

- `claims`: the submission, including the raw form as JSONB, and the manager note (R8). Incomplete claims are kept.
- `bills`: only claims with all fields. `employee_id` is copied here so the daily total needs no join.
- `decisions`: audit record with rule number, reason and time.

## Partitioning
`bills` is range-partitioned by month on `bill_date` (2025-01 to 2027-12, plus `bills_other`).
Both frequent queries filter on `bill_date`, so the planner reads one partition; the
[query plans](query_plans.md) show only `bills_2026_01` being scanned.

What it costs:
- Keys must include `bill_date`: the primary key is `(id, bill_date)` and `claim_id` is unique
  per `(claim_id, bill_date)`.
- A lookup by `employee_id` or `claim_id` without a date has to visit every partition.
- Months after 2027-12 need new partitions.

At 50,000 rows the indexes matter far more than the partitions. The partitions are there for
growth: at 50 million rows each query still works on one month, and old months can be detached.

## Indexes
| Index | Columns | Query | Without, then with (50,000 rows) |
|---|---|---|---|
| `uq_bills_identity` (unique, `WHERE status <> 'needs_more_info'`) | bill_no, bill_date, amount, vendor | R2 same bill | 0.62 ms, 0.04 ms |
| (same index) | | R2 same bill, other vendor | 0.65 ms, 0.04 ms |
| `ix_bills_emp_date` | employee_id, bill_date | R3 daily total | 0.54 ms, 0.06 ms |
| (same index) | | R9 monthly total, a range on `bill_date` | 0.67 ms, 0.07 ms |

"Without" already benefits from partition pruning: it scans one month, not the whole table.
`vendor` is last so that one index serves both R2 lookups. Timings are from one laptop run.

## Kickoff change
R8 added a `manager_note` column to `claims`; R9 added a monthly total query. The column was added
with [`db/migrations/001_manager_note.sql`](../db/migrations/001_manager_note.sql), tested on a
database holding 50,000 history rows (all kept). The monthly query reused `ix_bills_emp_date` and
read one monthly partition, so no new index was needed.
