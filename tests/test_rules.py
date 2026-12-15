from datetime import date, time

import pytest

from app.models import Claim
from app.rules import evaluate, load_policy

P = load_policy()
TODAY = date(2026, 1, 20)
GST = "29ABCDE1234F1Z5"


def claim(**kw) -> Claim:
    base = dict(employee_id="E1", vendor="Cafe", bill_no="B1", bill_date=date(2026, 1, 15),
                amount=300, category="meal", trip_purpose="client visit", submitted_on=TODAY)
    base.update(kw)
    return Claim(**base)


def outcome(c: Claim, **kw) -> tuple[str, str]:
    d = evaluate(c, P, **kw)
    return d.decision, d.rule_no


def test_valid_meal_approved():
    assert outcome(claim()) == ("approve", "OK")


def test_missing_field_needs_info():
    assert outcome(claim(bill_no=None)) == ("needs_more_info", "R1")


def test_meal_daily_cap():
    assert outcome(claim(amount=300), meal_total=600) == ("reject", "R3")
    assert outcome(claim(amount=200), meal_total=600) == ("approve", "OK")


def test_cab_before_9pm_rejected_but_airport_ok():
    cab = dict(category="cab", amount=400, bill_time=time(14, 0))
    assert outcome(claim(**cab)) == ("reject", "R4")
    assert outcome(claim(is_airport=True, **cab)) == ("approve", "OK")


def test_hotel_over_limit_needs_prior_approval():
    hotel = dict(category="hotel", amount=9000, nights=2, gst_no=GST)
    assert outcome(claim(**hotel)) == ("needs_more_info", "R5")
    assert outcome(claim(prior_approval=True, **hotel)) == ("approve", "OK")


def test_old_and_future_bills():
    assert outcome(claim(bill_date=date(2025, 11, 1))) == ("reject", "R7")
    assert outcome(claim(bill_date=date(2026, 2, 1))) == ("needs_more_info", "R7")


def test_large_bill_needs_valid_gst():
    assert outcome(claim(amount=700, gst_no="BAD")) == ("needs_more_info", "R6")


def test_rejection_wins_over_missing_gst():
    assert outcome(claim(amount=900)) == ("reject", "R3")


def test_blank_purpose_counts_as_missing():
    assert outcome(claim(trip_purpose="   ")) == ("needs_more_info", "R1")


def test_amount_is_rounded_to_paise():
    assert claim(amount=100.006).amount == 100.01
    with pytest.raises(ValueError):
        claim(amount=0.001)


def test_weekend_bill_needs_manager_note():
    saturday = date(2026, 1, 17)
    assert outcome(claim(bill_date=saturday)) == ("needs_more_info", "R8")
    assert outcome(claim(bill_date=saturday, manager_note="ok by R. Menon")) == ("approve", "OK")
    assert outcome(claim(bill_date=saturday, manager_note="   ")) == ("needs_more_info", "R8")


def test_monthly_cap_counts_approved_bills_of_the_month():
    train = dict(category="train", amount=6000, gst_no=GST)
    assert outcome(claim(**train), month_total=19800) == ("reject", "R9")
    assert outcome(claim(**train), month_total=19000) == ("approve", "OK")
