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
It was run again after later reader changes to confirm nothing regressed (not to tune); the
predictions did not change. Predictions: [`predictions/test.csv`](../predictions/test.csv).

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

## Kickoff rules R8 and R9
After adding the rules, the older claims were relabelled with manager notes (see [DATA.md](../DATA.md)).
Results: dev 100%, test 100%, kickoff claims (27) 100%. The kickoff claims were written for these
rules by the same author, so they confirm the rules work and are not an independent score.

## Hand-written challenge bills
A second team member wrote 23 bills in their own style without seeing the code
([`data/challenge/`](../data/challenge/)). Labels follow [POLICY.md](../policy/POLICY.md).
`docker compose run --rm tools python -m scripts.challenge data/challenge/batch_a.txt`

| Batch | Bills | System, first run | System, final | Keyword baseline | Majority baseline |
|---|---|---|---|---|---|
| A (used to fix the reader) | 11 | 45.5% decision, 18.2% with rule | 100% | 27.3% | 36.4% |
| B (run once after the fixes, not fixed on) | 12 | | **83.3%** | 33.3% | 58.3% |

How batch B was used: its text was shared with the author in chat before the fixes were made, so
it is not a fully blind test. The fixes used only batch A's layouts. The two misses are `Ride ID:`
as a bill number and the date `2026/12/05`; both ask for more information and neither approves
wrongly. The system never approved a bill wrongly on either batch.

The 100% on batch A is not a result: the reader was fixed from those bills. A clean figure needs a
new batch the author has not seen.

## LLM reader (measured; off by default)
On a laptop GPU: `qwen2.5:3b` through Ollama, `python -m scripts.compare_reader`.
Bills right on decision and rule, patterns alone against patterns plus model:

| Bills | n | Patterns | + model, first run | + model, after fix | Wrongly approved (after fix) |
|---|---|---|---|---|---|
| Dev, unchanged | 80 | 80 | 70 | 72 | 0 |
| New total label (`To Pay:`) | 20 | 1 | 16 | 17 | 0 |
| New bill number label | 20 | 1 | 1 | 1 | 0 |
| Month-first dates | 20 | 3 | 9 | 9 | 1 |
| Batch A (hand-written) | 11 | 11 | 8 | 9 | 1 |
| Batch B (hand-written) | 12 | 10 | 10 | 10 | 0 |

The model reads unfamiliar total labels well (1 to 17 of 20) but lowers accuracy on layouts the
patterns already read, and still approved two bills it should not have. The first run found that
the model invents bill times; the fix (a model value must appear in the bill) removed the 3
wrongly approved dev claims. The model is therefore **off by default**: the rule for turning it on
was no wrong approvals and no loss on dev, and it meets neither. An earlier Groq run
(`openai/gpt-oss-20b`) was cut short by the free tier's daily limit and is inconclusive.
A local call takes about 5 seconds.

## Where it is expected to fail
Not measured; these follow from how the extractor works.
- Totals with other labels (`To Pay`, `Balance Due`) or on a different line from the number.
- Dates such as `2026/12/05`; bill numbers labelled `Ride ID`.
- Category words outside the keyword lists.
- An address or slogan on the first line being read as the vendor name.
- A month-first date whose day-first reading is also inside the trip, or with no trip dates given.
- OCR noise, spelling errors, other languages.
