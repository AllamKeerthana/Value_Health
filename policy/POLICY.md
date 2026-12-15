# Expense Reimbursement Policy

Applies to meal, cab, hotel and train bills. Amounts are in INR. Limits are set in
`policy.yaml`. Every decision cites one rule number.

## Decisions
- **approve**: no rule below is triggered (cited as `OK`).
- **reject**: the claim is not payable.
- **needs_more_info**: the claim can be resubmitted with the missing item.

## Rules
| Rule | Requirement | If broken |
|---|---|---|
| R1 | The claim has vendor, bill number, date, amount, category and trip purpose. A total that is missing or conflicting counts as missing. | needs_more_info |
| R2 | A bill (same vendor, bill number, date and amount) is claimed once only. Case and spacing are ignored. A bill still marked needs_more_info may be resubmitted. The same number, date and amount under another vendor name is held for review. | reject; needs_more_info if only the vendor differs |
| R3 | Approved meals for one employee may total at most 800 per bill date. A claim that would cross the cap is rejected in full. | reject |
| R4 | Cabs are paid only for bills at or after 21:00, or for airport trips. | reject; needs_more_info if the time is missing |
| R5 | Hotel rate per night above 4,000 needs prior approval. | needs_more_info |
| R6 | Bills above 500 carry a valid 15-character GST number. | needs_more_info |
| R7 | Claims are submitted within 30 days of the bill date. A bill dated after submission is queried. | reject; needs_more_info if future-dated |

## Dates
Bill dates are read day first. A date that could also be month first, and falls outside the trip
dates when read day first, counts as missing (R1).

## Order of checks
The first rule that triggers decides: **R1, R2, R7, R3, R4, R6, R5**.
Rejections are checked before requests for information, except that R1 must pass first.

## Not covered yet
Grade-based limits, travel-date checks and train class limits. Rules announced at
kickoff are added here and in `policy.yaml`.
