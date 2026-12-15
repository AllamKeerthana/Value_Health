# Architecture

```
claim form + bill text
  -> app/extract.py   fill empty fields from the text (patterns)
       app/llm.py      optional second reader: fills gaps, disagreement empties the field
  -> app/service.py   one transaction:
       store claim -> R1 -> lock employee+date -> R2 same bill, then same bill under another vendor (SQL) -> meal total (SQL)
       -> app/rules.py -> store bill -> store decision
  -> {decision, rule_no, reason}
```

| Choice | Reason |
|---|---|
| Deterministic rules, no model in the decision | Same input gives the same answer and an exact rule number |
| LLM reads, never decides | Layouts vary; decisions must stay repeatable and traceable |
| Accept only values present in the bill | A model cannot invent an amount or number |
| Leave unclear fields empty | A wrong guess could pay a wrong amount; R1 asks instead |
| Advisory lock per employee and date | Parallel meal claims cannot both fit under the cap |
| Hold a bill that differs only in vendor name | A misread vendor cannot get one bill paid twice |
| Partial unique index | The database, not only the app, blocks a second claim for one bill |

Limits live in `policy/policy.yaml`. A new rule is one YAML entry, one function in `app/rules.py`,
its place in `CHECKS`, and a row in `policy/POLICY.md`.
