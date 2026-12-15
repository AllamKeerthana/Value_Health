from datetime import date, time
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

Category = Literal["meal", "cab", "hotel", "train"]
Verdict = Literal["approve", "reject", "needs_more_info"]
MAX_AMOUNT = 100_000_000  # NUMERIC(10,2) limit in db/schema.sql


class Claim(BaseModel):
    """Claim form plus bill fields. Bill fields may come from `bill_text`."""

    employee_id: str = Field(min_length=1)
    grade: Optional[str] = None
    trip_purpose: Optional[str] = None
    manager_note: Optional[str] = None
    travel_start: Optional[date] = None
    travel_end: Optional[date] = None
    bill_text: Optional[str] = Field(default=None, max_length=20_000)

    vendor: Optional[str] = None
    bill_no: Optional[str] = None
    bill_date: Optional[date] = None
    bill_time: Optional[time] = None
    amount: Optional[float] = Field(default=None, gt=0, lt=MAX_AMOUNT)
    category: Optional[Category] = None
    gst_no: Optional[str] = None
    nights: int = Field(default=1, ge=1)  # hotel only
    is_airport: bool = False              # cab only
    prior_approval: bool = False          # hotel only
    submitted_on: Optional[date] = None   # defaults to today in rules

    @field_validator("vendor", "bill_no", "gst_no")
    @classmethod
    def normalise(cls, v: Optional[str]) -> Optional[str]:
        # Case and spacing must not let the same bill slip past the duplicate check.
        return " ".join(v.split()).upper() or None if v else None

    @field_validator("trip_purpose", "manager_note")
    @classmethod
    def blank_is_missing(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() or None if v else None

    @field_validator("amount")
    @classmethod
    def to_paise(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        if round(v, 2) <= 0:
            raise ValueError("amount must be at least 0.01")
        return round(v, 2)

    @model_validator(mode="after")
    def travel_dates_in_order(self):
        if self.travel_start and self.travel_end and self.travel_end < self.travel_start:
            raise ValueError("travel_end is before travel_start")
        return self


class Decision(BaseModel):
    decision: Verdict
    rule_no: str
    reason: str
