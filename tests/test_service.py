"""Needs PostgreSQL with db/schema.sql loaded. Skipped when DATABASE_URL is unset."""
import os
import uuid
from datetime import date

import pytest

from app import db, service
from app.models import Claim
from app.rules import load_policy

pytestmark = pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL not set")
P = load_policy()


@pytest.fixture
def conn():
    with db.connect() as c:
        c.execute("SELECT 1")  # open a transaction, so the service only takes a savepoint
        yield c
        c.rollback()  # leave no test rows behind


def claim(emp: str, **kw) -> Claim:
    base = dict(employee_id=emp, vendor="Cafe", bill_no=uuid.uuid4().hex, bill_date=date(2026, 1, 15),
                amount=300, category="meal", trip_purpose="client visit", submitted_on=date(2026, 1, 20))
    base.update(kw)
    return Claim(**base)


def run(conn, c: Claim) -> str:
    return service.decide_claim(conn, c, P).rule_no


def test_duplicate_bill_rejected_ignoring_case(conn):
    emp, bill = uuid.uuid4().hex, uuid.uuid4().hex
    assert run(conn, claim(emp, bill_no=bill)) == "OK"
    assert run(conn, claim(emp, bill_no=bill, vendor="  cafe ")) == "R2"


def test_same_bill_under_another_vendor_name_is_held(conn):
    emp, bill = uuid.uuid4().hex, uuid.uuid4().hex
    assert run(conn, claim(emp, bill_no=bill)) == "OK"
    d = service.decide_claim(conn, claim(emp, bill_no=bill, vendor="Welcome"), P)
    assert (d.decision, d.rule_no) == ("needs_more_info", "R2")


def test_bill_awaiting_info_can_be_resubmitted(conn):
    emp, bill = uuid.uuid4().hex, uuid.uuid4().hex
    assert run(conn, claim(emp, bill_no=bill, amount=700)) == "R6"
    assert run(conn, claim(emp, bill_no=bill, amount=700, gst_no="29ABCDE1234F1Z5")) == "OK"


def test_cap_counts_only_approved_meals(conn):
    emp = uuid.uuid4().hex
    assert run(conn, claim(emp, amount=500)) == "OK"
    assert run(conn, claim(emp, amount=400)) == "R3"
    assert run(conn, claim(emp, amount=300)) == "OK"


def test_every_claim_gets_one_audit_row(conn):
    emp = uuid.uuid4().hex
    assert run(conn, claim(emp, vendor=None)) == "R1"
    rows = conn.execute(
        "SELECT d.rule_no FROM decisions d JOIN claims c ON c.id = d.claim_id WHERE c.employee_id = %s", (emp,)
    ).fetchall()
    assert rows == [("R1",)]


def test_monthly_cap_is_summed_in_sql_per_employee_and_month(conn):
    emp = uuid.uuid4().hex
    train = dict(category="train", gst_no="29ABCDE1234F1Z5")
    assert run(conn, claim(emp, amount=9900, **train)) == "OK"
    assert run(conn, claim(emp, amount=9900, **train)) == "OK"
    assert run(conn, claim(emp, amount=6000, **train)) == "R9"
    assert run(conn, claim(emp, amount=6000, bill_date=date(2025, 12, 31), **train)) == "OK"  # other month
    assert run(conn, claim(uuid.uuid4().hex, amount=6000, **train)) == "OK"  # other employee


def test_manager_note_is_stored(conn):
    emp = uuid.uuid4().hex
    assert run(conn, claim(emp, bill_date=date(2026, 1, 17), manager_note="ok by R. Menon")) == "OK"
    note = conn.execute("SELECT manager_note FROM claims WHERE employee_id = %s", (emp,)).fetchone()[0]
    assert note == "ok by R. Menon"
