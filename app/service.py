"""Orchestration: the one place that ties rules and DB together."""
import logging

from app import db, rules
from app.extract import fill_from_text
from app.models import Claim, Decision

log = logging.getLogger("uvicorn.error")


def _duplicate(original_claim_id: int | None) -> Decision:
    ref = f" (claim {original_claim_id})" if original_claim_id else ""
    return Decision(decision="reject", rule_no="R2", reason=f"Bill was already claimed{ref}.")


def decide_claim(conn, claim: Claim, policy: dict) -> Decision:
    """Extract, decide and persist claim, bill and audit record in ONE transaction."""
    claim = fill_from_text(claim)
    with conn.transaction():
        claim_id = db.insert_claim(conn, claim)
        decision = rules.check_complete(claim)  # incomplete claims get no bill row

        if decision is None:
            db.lock_employee_day(conn, claim)
            original = db.find_duplicate(conn, claim)
            if original:
                decision = _duplicate(original)
            elif lookalike := db.find_lookalike(conn, claim):
                decision = Decision(
                    decision="needs_more_info", rule_no="R2",
                    reason=f"Possible duplicate of claim {lookalike}: same bill number, date and amount.")
                db.insert_bill(conn, claim_id, claim, decision.decision)
            else:
                decision = rules.evaluate(claim, policy, db.approved_meal_total(conn, claim),
                                          db.approved_month_total(conn, claim))
                if not db.insert_bill(conn, claim_id, claim, decision.decision):
                    decision = _duplicate(None)  # another request inserted it first

        db.insert_decision(conn, claim_id, decision)
    log.info("claim=%s decision=%s rule=%s", claim_id, decision.decision, decision.rule_no)
    return decision
