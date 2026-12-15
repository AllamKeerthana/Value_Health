# API

Interactive OpenAPI docs: `/docs`.

| Method and path | Body | Returns |
|---|---|---|
| `GET /` | | Web form that calls `/claims/decide` |
| `GET /health` | | `{"status": "ok"}` (does not check the database) |
| `GET /version` | | `{"commit", "model"}`; the LLM name is appended when configured |
| `POST /extract` | `{"text": "..."}` | fields found in the bill text |
| `POST /claims/decide` | claim | `{"decision", "rule_no", "reason"}`; stores the claim |

## Claim
Required: `employee_id`. To be approved a claim also needs `trip_purpose` and, typed or read from
`bill_text`: `vendor`, `bill_no`, `bill_date`, `amount`, `category` (`meal`, `cab`, `hotel`, `train`).

Optional: `manager_note` (needed for bills dated on a weekend), `grade`, `travel_start`, `travel_end`, `bill_time`, `gst_no`, `nights` (default 1),
`is_airport`, `prior_approval`, `submitted_on` (default today). Typed values win over the bill text.

## Errors
| Code | Meaning |
|---|---|
| 422 | Invalid input |
| 503 | Database unavailable; nothing was saved |
