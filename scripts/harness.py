"""One command to check the system before and after a change. Needs DATABASE_URL.

    python -m scripts.harness

Gates (non-zero exit on failure): lint, tests, dev accuracy, and no stress case may read a
value wrongly or approve a bill it should not.
Stress report: dev bills rewritten in layouts the reader was not built for. It shows how the
system fails beyond those two gates; it is not an accuracy score, and never touches the test set.
"""
import os
import re
import subprocess
import sys
from datetime import date

from app.extract import extract_fields
from scripts.evaluate import accuracy, load, run_system

DEV_FLOOR = 1.0  # decision-and-rule accuracy on dev must not fall below this
_TOTAL_LABEL = r"(?m)^(Grand Total|Total Amount Rs\.|Total: Rs|Total|Amount Payable):?"

CHANGES = {
    "new total label": lambda t: re.sub(_TOTAL_LABEL, "To Pay:", t),
    "total on next line": lambda t: re.sub(_TOTAL_LABEL + " ", "Total\n", t),
    "new bill no. label": lambda t: re.sub(r"(?m)^(Bill No:|Invoice No\.|Bill #|Receipt:|Ref)", "Txn ID:", t),
    "month-first date": lambda t: re.sub(r"\b(\d\d)/(\d\d)/(\d{4})", r"\2/\1/\3", t),
    "greeting on top": lambda t: "Welcome!\n" + t,
    "all lower case": str.lower,
}


def outcomes(rows: list[dict], change) -> dict:
    """Run the changed bills and sort what happened to the ones that did change."""
    changed = [{**r, "bill_text": change(r["bill_text"])} for r in rows]
    preds = run_system(changed)
    tally = dict(bills=0, correct=0, asked=0, wrong=0, paid_wrongly=0, misread=0)
    for old, new, (decision, rule) in zip(rows, changed, preds):
        if old["bill_text"] == new["bill_text"]:
            continue
        want = old["expected"]
        travel = tuple(date.fromisoformat(old["form"][k]) for k in ("travel_start", "travel_end"))
        before, after = (extract_fields(r["bill_text"], travel) for r in (old, new))
        tally["bills"] += 1
        # A value that changed is worse than a missing one: nobody is asked to check it.
        tally["misread"] += any(str(after[k]).lower() != str(before[k]).lower()
                                for k in before.keys() & after.keys())
        if (decision, rule) == (want["decision"], want["rule_no"]):
            tally["correct"] += 1
        elif decision == "needs_more_info":
            tally["asked"] += 1
        else:
            tally["wrong"] += 1
            tally["paid_wrongly"] += decision == "approve"
    return tally


def main() -> None:
    os.environ.pop("LLM_API_KEY", None)  # repeatable, and no API quota used
    failed = []
    for name, cmd in (("lint", ["ruff", "check", "--no-cache", "."]),
                      ("tests", ["pytest", "-q", "-p", "no:cacheprovider", "-p", "no:warnings"])):
        if subprocess.run([sys.executable, "-m", *cmd]).returncode:
            failed.append(name)

    rows = load("dev")
    decision, full = accuracy(rows, run_system(rows))
    print(f"\ndev: decision {decision:.1%}, decision + rule {full:.1%}")
    if full < DEV_FLOOR:
        failed.append("dev accuracy")

    print(f"\n{'stress (dev bills)':<20}{'changed':>8}{'correct':>8}{'asked':>7}{'wrong':>7}"
          f"{'paid wrongly':>14}{'misread':>9}")
    for name, change in CHANGES.items():
        t = outcomes(rows, change)
        print(f"{name:<20}{t['bills']:>8}{t['correct']:>8}{t['asked']:>7}{t['wrong']:>7}"
              f"{t['paid_wrongly']:>14}{t['misread']:>9}")
        if t["paid_wrongly"] or t["misread"]:
            failed.append(f"stress: {name}")

    print("\nFAILED: " + ", ".join(failed) if failed else "\nall gates passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
