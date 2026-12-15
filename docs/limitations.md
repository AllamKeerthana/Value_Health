# Known limitations

- Plain-text bills only; no PDF or image input.
- Extraction covers the layouts in our generator. Accuracy on other bills is unmeasured
  ([evaluation](evaluation.md)).
- Without a label, the first line is assumed to be the vendor name.
- Hand-written bills: 83.3% on a batch run once; layouts such as `2026/12/05` and `Ride ID:` are not read.
- Category comes from keywords in the bill.
- Duplicates need the same bill number, date and amount as read. A retyped number escapes.
- Month-first dates are read day-first when there are no trip dates, or both readings fit the trip.
- A rejected bill cannot be resubmitted (R2), even to correct a wrong form field.
- Airport flag, nights and prior approval are taken from the form on trust. No authentication.
- Grade and travel dates are stored but no rule uses them.
- The LLM reader is off by default: its one complete live run lowered dev accuracy, and the re-run
  was cut short by the free tier's daily limit ([evaluation](evaluation.md)).
- With the LLM on, bill text is sent to the provider. Use synthetic bills only.
- No policy retrieval.
- Monthly partitions end at 2027-12; later dates fall into `bills_other`.
- The web form has no fields for typing bill values; it sends the bill text.
- Synthetic data only; see [DATA.md](../DATA.md).
- No deployed URL.
