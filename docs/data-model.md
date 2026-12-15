# Data model

PostgreSQL 16. Schema: [`db/schema.sql`](../db/schema.sql).

```
claims 1 --- 0..1 bills
claims 1 --- 1    decisions
```

- `claims`: the submission, including the raw form as JSONB. Incomplete claims are kept.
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
| `uq_bills_identity` (unique, `WHERE status <> 'needs_more_info'`) | bill_no, bill_date, amount, vendor | R2 same bill | 0.41 ms, 0.02 ms |
| (same index) | | R2 same bill, other vendor | 0.34 ms, 0.05 ms |
| `ix_bills_emp_date` | employee_id, bill_date | R3 | 0.69 ms, 0.03 ms |

"Without" already benefits from partition pruning: it scans one month, not the whole table.
`vendor` is last so that one index serves both R2 lookups. Timings are from one laptop run.
