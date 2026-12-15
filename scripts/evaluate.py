"""Run a labelled split through the real pipeline and compare with two baselines.

    python -m scripts.evaluate --split dev              # needs DATABASE_URL
    python -m scripts.evaluate --split test --score-only   # scores the committed predictions

Claims run against empty temporary copies of the tables inside a rolled-back
transaction, so results do not depend on what is already in the database.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from app import db, llm, rules, service
from app.models import Claim

Result = tuple[str, str]  # decision, rule number


def load(split: str) -> list[dict]:
    text = Path(f"data/{split}.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def run_system(rows: list[dict]) -> list[Result]:
    policy = rules.load_policy()
    out = []
    with db.connect() as conn:
        for table in ("claims", "bills", "decisions"):  # temp tables shadow the real ones
            conn.execute(f"CREATE TEMP TABLE {table} (LIKE public.{table} INCLUDING ALL)")
        for r in rows:
            d = service.decide_claim(conn, Claim(**r["form"], bill_text=r["bill_text"]), policy)
            out.append((d.decision, d.rule_no))
        conn.rollback()
    return out


def majority_baseline(rows: list[dict]) -> list[Result]:
    """Always answer the most common dev label."""
    common = Counter((r["expected"]["decision"], r["expected"]["rule_no"]) for r in load("dev"))
    return [common.most_common(1)[0][0]] * len(rows)


def keyword_baseline(rows: list[dict]) -> list[Result]:
    """Ask for information if an obvious keyword is absent, otherwise approve."""
    def one(r: dict) -> Result:
        text = r["bill_text"].lower()
        complete = r["form"]["trip_purpose"] and all(w in text for w in ("total", "date", "bill"))
        return ("approve", "OK") if complete else ("needs_more_info", "R1")

    return [one(r) for r in rows]


def accuracy(rows: list[dict], preds: list[Result]) -> tuple[float, float]:
    """(decision accuracy, decision-and-rule accuracy)."""
    want = [(r["expected"]["decision"], r["expected"]["rule_no"]) for r in rows]
    n = len(rows)
    return (sum(w[0] == p[0] for w, p in zip(want, preds)) / n,
            sum(w == p for w, p in zip(want, preds)) / n)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test", "kickoff"], required=True)
    ap.add_argument("--score-only", action="store_true", help="score predictions/<split>.csv")
    ap.add_argument("--errors", action="store_true", help="list wrong claims")
    args = ap.parse_args()

    rows = load(args.split)
    path = Path(f"predictions/{args.split}.csv")
    if args.score_only:
        saved = {p["claim_id"]: (p["decision"], p["rule_no"]) for p in csv.DictReader(path.open())}
        preds = [saved[r["id"]] for r in rows]
    else:
        preds = run_system(rows)
        path.parent.mkdir(exist_ok=True)
        with path.open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["claim_id", "decision", "rule_no"])
            w.writerows([r["id"], *p] for r, p in zip(rows, preds))

    if not args.score_only:
        reader = f"patterns + {llm.model_name()}, {llm.failures} failed calls" if llm.model_name() else "patterns only"
        print(f"reader: {reader}")
    print(f"{args.split}: {len(rows)} claims\n{'method':<18}{'decision':>10}{'+ rule':>10}")
    for name, result in (("system", preds), ("keyword baseline", keyword_baseline(rows)),
                         ("majority baseline", majority_baseline(rows))):
        dec, full = accuracy(rows, result)
        print(f"{name:<18}{dec:>10.1%}{full:>10.1%}")

    if args.errors:
        for r, p in zip(rows, preds):
            want = (r["expected"]["decision"], r["expected"]["rule_no"])
            if want != p:
                print(f"{r['id']} {r['scenario']} quirks={r['quirks']} want={want} got={p}")


if __name__ == "__main__":
    main()
