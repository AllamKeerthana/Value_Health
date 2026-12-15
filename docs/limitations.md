# Known limitations

- Plain-text bills only; no PDF or image input.
- Extraction covers the layouts in our generator. Accuracy on other bills is unmeasured
  ([evaluation](evaluation.md)).
- Without a label, the first line is assumed to be the vendor name.
- Category comes from keywords in the bill.
- The duplicate check needs the same vendor name apart from case and spacing.
- A rejected bill cannot be resubmitted (R2), even to correct a wrong form field.
- Airport flag, nights and prior approval are taken from the form on trust. No authentication.
- Grade and travel dates are stored but no rule uses them.
- No LLM and no policy retrieval.
- Synthetic data only; see [DATA.md](../DATA.md).
- No deployed URL.
