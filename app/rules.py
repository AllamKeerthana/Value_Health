"""Pure policy logic: no DB, no network.

Each check returns a Decision if it fires, otherwise None. The first firing
check wins; if none fire the claim is approved. Parameters come from
policy/policy.yaml; the wording is in policy/POLICY.md.
R2 (duplicate bill) needs the database and lives in app/service.py.
"""
import re
from datetime import date
from pathlib import Path

import yaml

from app.models import Claim, Decision

POLICY_PATH = Path(__file__).resolve().parent.parent / "policy" / "policy.yaml"
GST_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
REQUIRED = ("vendor", "bill_no", "bill_date", "amount", "category", "trip_purpose")


def load_policy(path: Path = POLICY_PATH) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["rules"]


def check_complete(c: Claim) -> Decision | None:
    """R1. Runs first, so later checks can assume these fields exist."""
    missing = [f for f in REQUIRED if getattr(c, f) in (None, "")]
    if missing:
        return Decision(decision="needs_more_info", rule_no="R1",
                        reason=f"Missing or unclear field(s): {', '.join(missing)}.")


def _r7_age(c: Claim, p: dict, **_):
    age = ((c.submitted_on or date.today()) - c.bill_date).days
    if age > p["R7"]["max_age_days"]:
        return Decision(decision="reject", rule_no="R7",
                        reason=f"Bill is older than {p['R7']['max_age_days']} days.")
    if age < 0:
        return Decision(decision="needs_more_info", rule_no="R7",
                        reason="Bill date is after the submission date.")


def _r3_meal(c: Claim, p: dict, meal_total: float):
    cap = p["R3"]["daily_cap"]
    if c.category == "meal" and meal_total + c.amount > cap:
        return Decision(decision="reject", rule_no="R3",
                        reason=f"Meals for the day would reach {meal_total + c.amount:.0f}, above the {cap} cap.")


def _r4_cab(c: Claim, p: dict, **_):
    after = p["R4"]["after_hour"]
    if c.category == "cab" and not c.is_airport:
        if c.bill_time is None:
            return Decision(decision="needs_more_info", rule_no="R4", reason="Cab bill time is missing.")
        if c.bill_time.hour < after:
            return Decision(decision="reject", rule_no="R4",
                            reason=f"Non-airport cab before {after}:00 is not reimbursable.")


def _r6_gst(c: Claim, p: dict, **_):
    if c.amount > p["R6"]["gst_threshold"] and not (c.gst_no and GST_RE.match(c.gst_no)):
        return Decision(decision="needs_more_info", rule_no="R6",
                        reason="Valid 15-character GST number required for this amount.")


def _r5_hotel(c: Claim, p: dict, **_):
    if c.category == "hotel" and c.amount / c.nights > p["R5"]["nightly_limit"] and not c.prior_approval:
        return Decision(decision="needs_more_info", rule_no="R5",
                        reason="Nightly rate above limit; prior approval required.")


# Rejections come before requests for information: no point asking for a GST
# number on a bill that will be rejected anyway.
CHECKS = [_r7_age, _r3_meal, _r4_cab, _r6_gst, _r5_hotel]


def evaluate(claim: Claim, policy: dict, meal_total: float = 0.0) -> Decision:
    incomplete = check_complete(claim)
    if incomplete:
        return incomplete
    for check in CHECKS:
        result = check(claim, policy, meal_total=meal_total)
        if result:
            return result
    return Decision(decision="approve", rule_no="OK", reason="All policy checks passed.")
