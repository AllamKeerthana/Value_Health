"""Load 50,000 seeded past claims (claim + bill + decision). Safe to run twice.

    python -m scripts.load_history
"""
import random
from collections import defaultdict
from datetime import date, timedelta

from app import db, rules

SEED = 99
ROWS = 50_000
ID_START = 1_000_000_000  # far from the sequences used by live claims
CATEGORIES = {"meal": (0.45, 80, 600), "cab": (0.30, 100, 900),
              "hotel": (0.10, 1500, 9000), "train": (0.15, 200, 2500)}


def history(seed: int = SEED, rows: int = ROWS):
    """Yield (id, employee, vendor, bill_no, bill_date, amount, category, status)."""
    rng = random.Random(seed)
    cap = rules.load_policy()["R3"]["daily_cap"]
    eaten: dict = defaultdict(float)
    names, weights = list(CATEGORIES), [c[0] for c in CATEGORIES.values()]
    for i in range(rows):
        category = rng.choices(names, weights)[0]
        _, low, high = CATEGORIES[category]
        employee = f"H{rng.randint(1, 800):04d}"
        day = date(2025, 6, 1) + timedelta(days=rng.randrange(540))
        amount = float(rng.randint(low, high))
        status = rng.choices(["approve", "reject", "needs_more_info"], [0.88, 0.07, 0.05])[0]
        if category == "meal" and status == "approve":
            if eaten[employee, day] + amount > cap:
                status = "reject"
            else:
                eaten[employee, day] += amount
        yield (ID_START + i, employee, f"{category.upper()} VENDOR {rng.randint(1, 200)}",
               f"HIS-{i}", day, amount, category, status)


def main() -> None:
    with db.connect() as conn:
        if conn.execute("SELECT 1 FROM claims WHERE id = %s", (ID_START,)).fetchone():
            print("history already loaded")
            return
        rows = list(history())
        with conn.cursor() as cur:
            with cur.copy("COPY claims (id, employee_id, raw) FROM STDIN") as copy:
                for r in rows:
                    copy.write_row((r[0], r[1], '{"source": "history"}'))
            with cur.copy("COPY bills (claim_id, employee_id, vendor, bill_no, bill_date, amount, "
                          "category, status) FROM STDIN") as copy:
                for r in rows:
                    copy.write_row(r)
            with cur.copy("COPY decisions (claim_id, decision, rule_no, reason) FROM STDIN") as copy:
                for r in rows:
                    copy.write_row((r[0], r[7], "HIST", "Loaded from synthetic history."))
    with db.connect() as conn:
        conn.autocommit = True
        conn.execute("VACUUM ANALYZE")
    print(f"loaded {len(rows)} historical claims")


if __name__ == "__main__":
    main()
