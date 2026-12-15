"""Score hand-made bills (format: data/challenge/template.txt). Needs DATABASE_URL.

    python -m scripts.challenge data/challenge/batch_a.txt
"""
import argparse
from pathlib import Path

from scripts.evaluate import accuracy, keyword_baseline, majority_baseline, run_system

SUBMITTED = "2026-12-10"
KEYS = {"expected", "purpose", "employee", "airport_trip", "nights", "prior_approval", "manager_note"}


def parse(text: str) -> list[dict]:
    rows = []
    for block in ("\n" + text).split("\n===")[1:]:
        name, _, rest = block.partition("\n")
        name = name.strip()
        head, sep, bill = rest.partition("\n---\n")
        fields = dict(line.split(":", 1) for line in head.splitlines() if ":" in line and line[0] != "#")
        fields = {k.strip(): v.strip() for k, v in fields.items()}
        expected = fields.get("expected", "").split()
        if not sep or not bill.strip() or len(expected) != 2 or fields.keys() - KEYS:
            raise ValueError(f"bill '{name}': check the 'expected' line, field names and '---'")
        if expected[0] not in ("approve", "reject", "needs_more_info"):
            raise ValueError(f"bill '{name}': unknown decision '{expected[0]}'")
        form = dict(employee_id=fields.get("employee") or name, trip_purpose=fields.get("purpose", ""),
                    submitted_on=SUBMITTED, nights=int(fields.get("nights") or 1),
                    is_airport=fields.get("airport_trip") == "yes",
                    prior_approval=fields.get("prior_approval") == "yes",
                    manager_note=fields.get("manager_note") or None)
        rows.append(dict(id=name, form=form, bill_text=bill.strip(),
                         expected={"decision": expected[0], "rule_no": expected[1]}))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("file", type=Path)
    rows = parse(ap.parse_args().file.read_text(encoding="utf-8-sig"))
    preds = run_system(rows)

    print(f"{len(rows)} bills\n{'method':<18}{'decision':>10}{'+ rule':>10}")
    for name, result in (("system", preds), ("keyword baseline", keyword_baseline(rows)),
                         ("majority baseline", majority_baseline(rows))):
        dec, full = accuracy(rows, result)
        print(f"{name:<18}{dec:>10.1%}{full:>10.1%}")
    for r, p in zip(rows, preds):
        want = (r["expected"]["decision"], r["expected"]["rule_no"])
        if want != p:
            print(f"{r['id']}: want {want[0]} {want[1]}, got {p[0]} {p[1]}")


if __name__ == "__main__":
    main()
