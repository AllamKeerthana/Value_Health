"""One-off for the kickoff policy change (R8): give claims dated on a weekend a manager note,
so their expected labels stay valid. Bill text and labels are not touched.

    python -m scripts.add_weekend_notes
"""
import json
from datetime import date, timedelta
from pathlib import Path

NOTE = "Weekend travel approved by manager"


def main() -> None:
    for name in ("dev", "test"):
        path = Path(f"data/{name}.jsonl")
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        changed = 0
        for r in rows:
            bill_day = date.fromisoformat(r["form"]["travel_start"]) + timedelta(days=1)  # generator: day - 1
            if bill_day.weekday() >= 5 and "manager_note" not in r["form"]:
                r["form"]["manager_note"] = NOTE
                changed += 1
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
        print(f"{name}: {changed} of {len(rows)} claims got a note")


if __name__ == "__main__":
    main()
