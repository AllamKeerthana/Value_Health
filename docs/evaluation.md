# Evaluation

```bash
docker compose run --rm tools python -m scripts.evaluate --split dev --errors
```
Each claim goes through the same code as the API, against empty temporary tables, and is rolled back.
"+ rule" also requires the right rule number.

## Results
| Method | Dev (80) decision | Dev + rule | Test (40) decision | Test + rule |
|---|---|---|---|---|
| System, before tuning | 65.0% | 57.5% | not run | not run |
| System | 100% | 100% | 100% | 100% |
| Keyword baseline (asks for info if `total`, `date`, `bill` or purpose is absent) | 40.0% | 33.8% | 37.5% | 32.5% |
| Majority baseline (always `approve`) | 50.0% | 50.0% | 50.0% | 50.0% |

The test split was committed before the extractor was tuned, and run once afterwards.
Predictions: [`predictions/test.csv`](../predictions/test.csv).

## Errors before tuning (dev)
34 claims were wrong on decision or rule.

- **32: extraction left a required field empty**, so R1 fired. A claim can miss more than one.

  | Field | Claims | Cause | Change |
  |---|---|---|---|
  | category | 18 | Missing keywords; vendor name and bill body disagreeing | More keywords; body read before vendor name |
  | bill_no | 6 | `Receipt:`, `Ref` | Labels added |
  | amount | 5 | `Amount Payable`, `Total Amount Rs. .../-` | Labels added |
  | vendor | 4 | Unlabelled first line | Used when it has no number, label or heading word |
  | bill_date | 4 | `15-12-2026`, `15 Dec 2026` | Formats added |
- **2: knock-on.** The first claim of a duplicate or daily-cap pair failed extraction, so the
  second was approved. R2 and R3 only see bills that were read and approved.

## Why 100% overstates the system
- One author wrote the generator, the policy, the rules and the extractor, so the extractor
  was tuned knowing what layouts exist.
- Test uses the same layouts as dev. It checks for overfitting to claims, not to layouts.
- Labels come from the scenarios and have not been reviewed by hand.

## Layout stress test (dev bills rewritten)
`docker compose run --rm tools python -m scripts.harness`

| Change | Bills changed | Still correct | Asked for info | Wrong decision | A value misread |
|---|---|---|---|---|---|
| New total label (`To Pay:`) | 78 | 6 | 72 | 0 | 0 |
| Total on the next line | 78 | 78 | 0 | 0 | 0 |
| New bill number label (`Txn ID:`) | 80 | 8 | 72 | 0 | 0 |
| Month-first date | 37 | 3 | 34 | 0 | 0 |
| Greeting line on top | 80 | 80 | 0 | 0 | 0 |
| All lower case | 80 | 80 | 0 | 0 | 0 |

Changes the reader does not understand now lead to a question, not a wrong value.

The first run of this test found silent mistakes: month-first dates (17 misread, 14 wrong
decisions) and a greeting read as the vendor (5 misread). Fixed by leaving a date unclear when
month-first is possible and day-first falls outside the trip, skipping greeting lines, and holding
a bill that matches another in everything but the vendor. The test set was run again after these
fixes; its results did not change.

## LLM reader (measured once, then fixed)
`openai/gpt-oss-20b` on Groq, `python -m scripts.compare_reader`. Right on decision and rule:

| Bills | n | Patterns | Patterns + LLM | Wrongly approved with LLM |
|---|---|---|---|---|
| Dev, unchanged | 80 | 80 | 69 | 4 |
| New total label (sample) | 20 | 1 | 15 | 1 |

1 and 2 calls failed respectively. The model helped on unfamiliar labels and hurt on known ones.
One cause was found in the code: when a bill showed two different totals, the model could pick
one. That is fixed and unit-tested, but **not re-measured**, because the free tier's daily request
limit was used up. The other errors have not been diagnosed. The reader is therefore off by default.

## Where it is expected to fail
Not measured; these follow from how the extractor works.
- Totals with other labels (`To Pay`, `Balance Due`) or on a different line from the number.
- Category words outside the keyword lists.
- An address or slogan on the first line being read as the vendor name.
- A month-first date whose day-first reading is also inside the trip, or with no trip dates given.
- OCR noise, spelling errors, other languages.
