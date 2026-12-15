"""Patterns alone against patterns + LLM, on dev claims and changed layouts.

    python -m scripts.compare_reader --sample 20 --batches data/challenge/batch_a.txt  # needs DATABASE_URL, LLM_*

Never touches the test set. --sample limits the changed-layout runs to save API quota.
"""
import argparse
import os
import random

from app import llm
from pathlib import Path

from scripts.challenge import parse
from scripts.evaluate import accuracy, load, run_system
from scripts.harness import CHANGES

SETS = ["new total label", "new bill no. label", "month-first date"]


def score(rows: list[dict], key: str | None) -> tuple[int, int]:
    """(claims right on decision and rule, claims wrongly approved)."""
    if key:
        os.environ["LLM_API_KEY"] = key
    else:
        os.environ.pop("LLM_API_KEY", None)
    preds = run_system(rows)
    right = round(accuracy(rows, preds)[1] * len(rows))
    paid = sum(p[0] == "approve" and r["expected"]["decision"] != "approve" for r, p in zip(rows, preds))
    return right, paid


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=20)
    ap.add_argument("--dev-only", action="store_true", help="skip the changed-layout runs")
    ap.add_argument("--batches", nargs="*", default=[], help="hand-written bill files to include")
    args = ap.parse_args()
    n = args.sample
    key = os.environ.get("LLM_API_KEY")
    if not llm.model_name():
        raise SystemExit("set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL")

    dev = load("dev")
    cases = [("dev, unchanged", dev)]
    for name in [] if args.dev_only else SETS:
        changed = [{**r, "bill_text": CHANGES[name](r["bill_text"])} for r in dev
                   if CHANGES[name](r["bill_text"]) != r["bill_text"]]
        cases.append((name, random.Random(1).sample(changed, min(n, len(changed)))))

    for path in args.batches:
        cases.append((Path(path).stem, parse(Path(path).read_text(encoding="utf-8-sig"))))

    print(f"model: {llm.model_name()}")
    print(f"{'bills':<20}{'n':>4}{'patterns':>10}{'+ LLM':>7}{'paid wrongly':>14}{'failed calls':>14}")
    for name, rows in cases:
        alone, _ = score(rows, None)
        before = llm.failures
        both, paid = score(rows, key)
        print(f"{name:<20}{len(rows):>4}{alone:>10}{both:>7}{paid:>14}{llm.failures - before:>14}", flush=True)


if __name__ == "__main__":
    main()
