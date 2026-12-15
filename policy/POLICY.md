# Expense Reimbursement Policy

## 1. Purpose and scope
This policy covers business expenses that employees pay themselves and claim back: meals, cabs,
hotels and train travel. Amounts are in INR. Other expenses are outside it.

Every claim receives one decision, one rule number and a one-line reason, and the result is
recorded. Limits are set in `policy.yaml`; if a number here and there differ, that file applies.

## 2. What to submit
One claim covers one bill.

| On the claim form | On the bill |
|---|---|
| Employee ID and grade | Vendor name |
| Manager note (weekend bills) | |
| Purpose of the trip | Bill number |
| Travel start and end dates | Bill date |
| Submission date | Final total |
| Airport trip (cabs) | Time (cabs) |
| Number of nights (hotels) | GST number (bills above 500) |
| Prior approval (hotels) | |

A value typed on the form is used in place of the one read from the bill.

## 3. Categories
| Category | Includes | Specific rules |
|---|---|---|
| Meal | Food and drink for the employee | R3 |
| Cab | Taxi and app-based rides | R4 |
| Hotel | Overnight stay | R5 |
| Train | Rail tickets | none |

R1, R2, R6, R7, R8 and R9 apply to every category.

## 4. Decisions
| Decision | Meaning | What the employee does |
|---|---|---|
| approve | No rule is triggered (cited as `OK`). | Nothing. |
| reject | The claim is not payable. | Nothing further under this bill. |
| needs_more_info | Something is missing, unclear or needs a person to look. | Supply it and submit again. |

## 5. Rules
| Rule | Requirement | If broken |
|---|---|---|
| R1 | The claim has vendor, bill number, date, amount, category and trip purpose. A total that is missing or conflicting counts as missing. | needs_more_info |
| R2 | A bill (same vendor, bill number, date and amount) is claimed once only. Case and spacing are ignored. A bill still marked needs_more_info may be resubmitted. The same number, date and amount under another vendor name is held for review. | reject; needs_more_info if only the vendor differs |
| R3 | Approved meals for one employee may total at most 800 per bill date. A claim that would cross the cap is rejected in full. | reject |
| R4 | Cabs are paid only for bills at or after 21:00, or for airport trips. | reject; needs_more_info if the time is missing |
| R5 | Hotel rate per night (total divided by nights) above 4,000 needs prior approval. | needs_more_info |
| R6 | Bills above 500 carry a valid 15-character GST number. | needs_more_info |
| R7 | Claims are submitted within 30 days of the bill date. A bill dated after submission is queried. | reject; needs_more_info if future-dated |
| R8 | A bill dated on a Saturday or Sunday carries a manager note. | needs_more_info |
| R9 | Approved bills for one employee may total at most 25,000 per bill month. A bill that would cross the cap is rejected in full. | reject |

### Examples
| Situation | Result |
|---|---|
| Lunch of 500, then dinner of 400 on the same date | Lunch approved; dinner rejected (R3) |
| Meals totalling exactly 800 | Approved |
| Cab at 21:00, not an airport trip | Approved |
| Cab at 14:00 to the airport | Approved |
| Hotel, 9,000 for two nights (4,500 a night), no approval | needs_more_info (R5) |
| Same bill submitted again in capital letters | Rejected (R2) |
| Bill exactly 30 days old | Accepted |
| Meal on a Saturday with no manager note | needs_more_info (R8) |
| Third train ticket of 6,000 after two of 9,900 in one month | Rejected (R9) |

## 6. Order of checks
The first rule that triggers decides: **R1, R2, R7, R3, R9, R4, R6, R5, R8**. Only that rule is cited, so a
resubmitted claim can be stopped by a later one. Rejections are checked before requests for
information, except that R1 must pass first.

## 7. Reading bills
- Dates are read day first. A date that could also be month first, and falls outside the trip dates
  when read day first, counts as missing.
- When the amount, date or any other field is unclear, the system asks. It does not guess.
- If two readers of the same bill disagree on a field, that field counts as missing.

## 8. Records
Each submission is stored with the form as received, the bill fields when complete, and an audit
record of the decision, rule, reason and time.

## 9. Not covered
Grade-based limits, checks of bill date against travel dates, and train class limits.
