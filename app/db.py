"""All SQL lives here. Parameterised queries only."""
import os
from datetime import timedelta

import psycopg

from app.models import Claim, Decision

# The two frequent reads. scripts/query_plans.py explains exactly these.
MEAL_TOTAL_SQL = (
    "SELECT COALESCE(SUM(amount), 0) FROM bills "
    "WHERE employee_id = %s AND bill_date = %s AND category = 'meal' AND status = 'approve'"
)
# ::numeric keeps the comparison numeric so the unique index can be used.
DUPLICATE_SQL = (
    "SELECT claim_id FROM bills WHERE vendor = %s AND bill_no = %s AND bill_date = %s "
    "AND amount = %s::numeric AND status <> 'needs_more_info'"
)
# Same bill under any vendor name: catches a misread or retyped vendor.
LOOKALIKE_SQL = (
    "SELECT claim_id FROM bills WHERE bill_no = %s AND bill_date = %s "
    "AND amount = %s::numeric AND status <> 'needs_more_info' LIMIT 1"
)


# New pattern added at kickoff (R9): a month's total per employee. Served by ix_bills_emp_date,
# and the date range lets the planner read one monthly partition.
MONTH_TOTAL_SQL = (
    "SELECT COALESCE(SUM(amount), 0) FROM bills "
    "WHERE employee_id = %s AND bill_date >= %s AND bill_date < %s AND status = 'approve'"
)


def connect() -> psycopg.Connection:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise psycopg.OperationalError("DATABASE_URL is not set")
    return psycopg.connect(url, connect_timeout=5)


def lock_employee_day(conn, claim: Claim) -> None:
    """Held until commit, so two parallel meal claims cannot both fit under the cap."""
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                 (f"{claim.employee_id}|{claim.bill_date}",))


def approved_meal_total(conn, claim: Claim) -> float:
    row = conn.execute(MEAL_TOTAL_SQL, (claim.employee_id, claim.bill_date)).fetchone()
    return float(row[0])


def approved_month_total(conn, claim: Claim) -> float:
    first = claim.bill_date.replace(day=1)
    following = (first + timedelta(days=32)).replace(day=1)
    return float(conn.execute(MONTH_TOTAL_SQL, (claim.employee_id, first, following)).fetchone()[0])


def find_duplicate(conn, claim: Claim) -> int | None:
    """Claim id that already holds this bill, if any."""
    row = conn.execute(DUPLICATE_SQL, (claim.vendor, claim.bill_no, claim.bill_date, claim.amount)).fetchone()
    return row[0] if row else None


def find_lookalike(conn, claim: Claim) -> int | None:
    row = conn.execute(LOOKALIKE_SQL, (claim.bill_no, claim.bill_date, claim.amount)).fetchone()
    return row[0] if row else None


def insert_claim(conn, claim: Claim) -> int:
    row = conn.execute(
        "INSERT INTO claims (employee_id, grade, trip_purpose, manager_note, travel_start, travel_end, raw) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",
        (claim.employee_id, claim.grade, claim.trip_purpose, claim.manager_note, claim.travel_start,
         claim.travel_end, claim.model_dump_json()),
    ).fetchone()
    return row[0]


def insert_bill(conn, claim_id: int, claim: Claim, status: str) -> bool:
    """False if the unique index says another claim already holds this bill."""
    row = conn.execute(
        "INSERT INTO bills (claim_id, employee_id, vendor, bill_no, bill_date, amount, category, gst_no, status) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) "
        "ON CONFLICT (vendor, bill_no, bill_date, amount) WHERE status <> 'needs_more_info' DO NOTHING "
        "RETURNING id",
        (claim_id, claim.employee_id, claim.vendor, claim.bill_no, claim.bill_date,
         claim.amount, claim.category, claim.gst_no, status),
    ).fetchone()
    return row is not None


def insert_decision(conn, claim_id: int, d: Decision) -> None:
    conn.execute(
        "INSERT INTO decisions (claim_id, decision, rule_no, reason) VALUES (%s,%s,%s,%s)",
        (claim_id, d.decision, d.rule_no, d.reason),
    )
