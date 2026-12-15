"""Claims that exercise the kickoff rules R8 and R9 (separate from the sealed sets).

    python -m scripts.generate_kickoff   ->  data/kickoff.jsonl
"""
import random
from datetime import timedelta
from pathlib import Path

from scripts.generate_claims import SUBMITTED, Group, write_jsonl

SEED = 31
OUT = Path("data/kickoff.jsonl")


def day_of_type(rng, weekend: bool):
    """A recent date that is (or is not) a Saturday or Sunday."""
    while True:
        day = SUBMITTED - timedelta(days=rng.randint(2, 25))
        if (day.weekday() >= 5) == weekend:
            return day


def build(name, rng, n, weekend, steps):
    g = Group(rng, name, n)
    g.day = day_of_type(rng, weekend)
    steps(g)
    return g.claims


def weekend_no_note(g):
    g.add("meal", 300.0, "needs_more_info", "R8")


def weekend_with_note(g):
    g.add("meal", 300.0, form={"manager_note": "Approved by R. Menon for client dinner"})


def weekday_control(g):
    g.add("meal", 300.0)


def over_monthly_cap(g):
    g.add("train", 9900.0)
    g.add("train", 9900.0)
    g.add("train", 6000.0, "reject", "R9")


def under_monthly_cap(g):
    g.add("train", 9900.0)
    g.add("train", 9900.0)
    g.add("train", 5000.0)  # total 24,800: allowed


def generate() -> list[dict]:
    rng = random.Random(SEED)
    plan = [("weekend_no_note", True, weekend_no_note), ("weekend_with_note", True, weekend_with_note),
            ("weekday_control", False, weekday_control), ("over_monthly_cap", False, over_monthly_cap),
            ("under_monthly_cap", False, under_monthly_cap)]
    claims, n = [], 900
    for name, weekend, steps in plan:
        for _ in range(3):
            n += 1
            claims += build(name, rng, n, weekend, steps)
    return claims


if __name__ == "__main__":
    rows = generate()
    write_jsonl(OUT, rows)
    print(f"{len(rows)} claims -> {OUT}")
