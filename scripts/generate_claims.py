"""Seeded synthetic claims. Each label follows policy/POLICY.md and is set by the
scenario, never by calling app/rules.py. All names are fictional.

    python -m scripts.generate_claims   ->  data/generated/claims.jsonl
"""
import json
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

SEED = 20261214
GROUPS_PER_SCENARIO = 6
SUBMITTED = date(2026, 12, 10)
OUT = Path("data/generated/claims.jsonl")
MESSY = 0.08  # chance per field of a less common layout

VENDORS = {
    "meal": ["Spice Route Kitchen", "Blue Plate Cafe", "Curry Leaf Restaurant", "Tandoor Tales", "Hotel Annapurna"],
    "cab": ["ZipRide", "Metro Cabs", "NightOwl Taxi", "Wheelio"],
    "hotel": ["Lakeview Residency", "Palm Court Inn", "Cedar Stay", "The Harbour Lodge"],
    "train": ["RailYatra Desk", "TrackBook Travels", "Junction Tickets"],
}
BODY = {
    "meal": ["Food bill - dine in", "Lunch for one", "Dinner", "Masala dosa, filter coffee"],
    "cab": ["Cab receipt", "Taxi fare", "Ride summary", "Point to point drop"],
    "hotel": ["Room charges", "Stay invoice - deluxe room", "Lodging"],
    "train": ["Train ticket", "Railway e-ticket, PNR 4421", "3A berth booking"],
}
PURPOSES = ["client visit", "vendor audit", "training workshop", "site inspection", "quarterly review"]


def gstin(rng) -> str:
    letters = lambda n: "".join(rng.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=n))  # noqa: E731
    return f"{rng.randint(10, 37)}{letters(5)}{rng.randint(1000, 9999)}{letters(1)}1Z{rng.randint(0, 9)}"


def render(rng, b: dict) -> tuple[str, list[str]]:
    """Bill fields -> bill text, plus the list of unusual layouts used."""
    quirks = []

    def pick(name, usual, unusual):
        if rng.random() < MESSY:
            quirks.append(name)
            return rng.choice(unusual)
        return rng.choice(usual)

    lines = [pick("bare_vendor", ["Vendor: {}", "Merchant: {}"], ["{}", "*** {} ***"]).format(b["vendor"])]
    lines.append(rng.choice(BODY[b["category"]]))
    if b["bill_no"]:
        label = pick("bill_no_label", ["Bill No:", "Invoice No.", "Bill #"], ["Receipt:", "Ref"])
        lines.append(f"{label} {b['bill_no']}")
    if b["bill_date"]:
        fmt = pick("date_format", ["%d/%m/%Y", "%Y-%m-%d"], ["%d-%m-%Y", "%d %b %Y"])
        lines.append(f"Date: {b['bill_date'].strftime(fmt)}")
    if b["bill_time"]:
        fmt = pick("time_format", ["%H:%M"], ["%I:%M %p", "%H.%M"])
        lines.append(f"Time: {datetime.combine(SUBMITTED, b['bill_time']).strftime(fmt)}")
    if b["gst_no"]:
        lines.append(f"{pick('gst_label', ['GSTIN:', 'GSTIN'], ['GST No:', 'GST Reg:'])} {b['gst_no']}")
    total = b["amount"]
    if b.get("unclear_total"):
        lines += [f"Total: {total:.2f}", f"Total: {total + rng.randint(20, 90):.2f}"]
    elif total is not None:
        if rng.random() < 0.3:
            lines += [f"Sub Total: {total * 0.95:.2f}", f"Tax: {total * 0.05:.2f}"]
        label = pick("total_label", ["Total:", "Grand Total:", "Total: Rs"], ["Amount Payable:", "Total Amount Rs."])
        lines.append(f"{label} {total:.2f}" + ("/-" if label.endswith("Rs.") else ""))
    return "\n".join(lines), quirks


class Group:
    """Claims that depend on each other (duplicates, daily cap) stay together."""

    def __init__(self, rng, scenario: str, n: int):
        self.rng, self.scenario, self.claims = rng, scenario, []
        self.gid = f"G{n:03d}"
        self.employee = f"E{n:03d}"
        self.day = SUBMITTED - timedelta(days=rng.randint(2, 25))

    def add(self, category, amount, decision="approve", rule="OK", form=None, **bill):
        rng = self.rng
        b = dict(vendor=rng.choice(VENDORS[category]), category=category, amount=amount,
                 bill_no=f"{category[:2].upper()}-{self.gid[1:]}{rng.randint(100, 999)}",
                 bill_date=self.day, bill_time=None, gst_no=None)
        if category == "cab":
            b["bill_time"] = time(rng.randint(21, 23), rng.randint(0, 59))
        if amount and amount > 500:
            b["gst_no"] = gstin(rng)
        b.update(bill)
        text, quirks = render(rng, b)
        day = b["bill_date"] or self.day
        f = dict(employee_id=self.employee, grade=rng.choice(["L1", "L2", "L3"]),
                 trip_purpose=rng.choice(PURPOSES), travel_start=str(day - timedelta(days=1)),
                 travel_end=str(day + timedelta(days=1)), submitted_on=str(SUBMITTED))
        f.update(form or {})
        self.claims.append(dict(
            id=f"{self.gid}-{len(self.claims) + 1}", group=self.gid, scenario=self.scenario,
            quirks=quirks, form=f, bill_text=text, expected={"decision": decision, "rule_no": rule}))
        return b


def money(rng, low, high) -> float:
    return float(rng.randrange(low, high, 10))


def ok_meal(g):
    g.add("meal", money(g.rng, 80, 500))


def ok_meal_gst(g):
    g.add("meal", money(g.rng, 510, 800))


def ok_cab(g):
    g.add("cab", money(g.rng, 120, 500))


def ok_airport_cab(g):
    g.add("cab", money(g.rng, 300, 500), bill_time=time(g.rng.randint(5, 17), 20), form={"is_airport": True})


def ok_hotel(g):
    nights = g.rng.choice([1, 2, 3])
    g.add("hotel", money(g.rng, 1500, 4000) * nights, form={"nights": nights})


def ok_hotel_approved(g):
    g.add("hotel", money(g.rng, 4500, 8000), form={"prior_approval": True})


def ok_train(g):
    g.add("train", money(g.rng, 200, 2500))


def missing_field(g):
    gap = g.rng.choice(["amount", "bill_no", "bill_date", "trip_purpose"])
    bill = {"bill_no": None} if gap == "bill_no" else {"bill_date": None} if gap == "bill_date" else {}
    g.add("meal", None if gap == "amount" else money(g.rng, 80, 500), "needs_more_info", "R1",
          form={"trip_purpose": ""} if gap == "trip_purpose" else None, **bill)


def unclear_total(g):
    g.add("meal", money(g.rng, 80, 400), "needs_more_info", "R1", unclear_total=True)


def duplicate(g):
    category = g.rng.choice(["meal", "cab", "train"])
    b = g.add(category, money(g.rng, 100, 350))
    again = {k: v for k, v in b.items() if k not in ("category", "amount")}
    if g.rng.random() < 0.5:
        again["vendor"] = again["vendor"].upper()
    g.add(category, b["amount"], "reject", "R2", **again)


def daily_cap(g):
    g.add("meal", money(g.rng, 420, 500))
    g.add("meal", money(g.rng, 400, 500), "reject", "R3")


def single_meal_over_cap(g):
    g.add("meal", money(g.rng, 810, 1500), "reject", "R3")


def day_cab(g):
    g.add("cab", money(g.rng, 120, 500), "reject", "R4", bill_time=time(g.rng.randint(7, 20), g.rng.randint(0, 59)))


def cab_without_time(g):
    g.add("cab", money(g.rng, 120, 500), "needs_more_info", "R4", bill_time=None)


def hotel_needs_approval(g):
    nights = g.rng.choice([1, 2])
    g.add("hotel", money(g.rng, 4200, 9000) * nights, "needs_more_info", "R5", form={"nights": nights})


def bad_gst(g):
    g.add("train", money(g.rng, 600, 2500), "needs_more_info", "R6",
          gst_no=g.rng.choice([None, "29ABCDE1234", "NOTAVAILABLE000"]))


def old_bill(g):
    g.add("meal", money(g.rng, 80, 500), "reject", "R7",
          bill_date=SUBMITTED - timedelta(days=g.rng.randint(31, 90)))


def boundary(g):
    """Exactly on a limit: all allowed."""
    case = g.rng.choice(["meal_800", "cab_21", "hotel_4000", "age_30", "gst_500"])
    if case == "meal_800":
        g.add("meal", 800.0)
    elif case == "cab_21":
        g.add("cab", money(g.rng, 120, 500), bill_time=time(21, 0))
    elif case == "hotel_4000":
        g.add("hotel", 4000.0)
    elif case == "age_30":
        g.add("meal", money(g.rng, 80, 500), bill_date=SUBMITTED - timedelta(days=30))
    else:
        g.add("meal", 500.0, gst_no=None)


SCENARIOS = [ok_meal, ok_meal_gst, ok_cab, ok_airport_cab, ok_hotel, ok_hotel_approved, ok_train,
             missing_field, unclear_total, duplicate, daily_cap, single_meal_over_cap, day_cab,
             cab_without_time, hotel_needs_approval, bad_gst, old_bill, boundary]


def generate(seed: int = SEED) -> list[dict]:
    rng = random.Random(seed)
    claims, n = [], 0
    for scenario in SCENARIOS:
        for _ in range(GROUPS_PER_SCENARIO):
            n += 1
            group = Group(rng, scenario.__name__, n)
            scenario(group)
            claims += group.claims
    return claims


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    rows = generate()
    write_jsonl(OUT, rows)
    print(f"{len(rows)} claims -> {OUT}")
