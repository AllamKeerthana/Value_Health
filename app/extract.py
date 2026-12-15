"""Bill text -> bill fields. A field that is missing or ambiguous is left out,
so rule R1 asks for it instead of the system guessing."""
import re
from datetime import date, datetime

from app import llm
from app.models import MAX_AMOUNT, Claim

_PATTERNS = {
    "vendor": r"(?im)^\s*(?:vendor|restaurant|hotel|merchant)\s*[:\-]\s*(.+)$",
    # The number must contain a digit, so "Cab receipt" + next line is not read as one.
    "bill_no": (r"(?i)\b(?:(?:bill|invoice)\s*(?:no\b\.?|number\b|#)|receipt\s*(?:no\b\.?|number\b|#|:)|"
                r"ref\b\.?(?:\s*no\b\.?)?)[ \t]*[:\-#]?[ \t]*((?=[A-Z0-9\-/]*\d)[A-Z0-9\-/]+)"),
    "gst_no": r"(?i)\bGST(?:IN)?\b\s*(?:no\b\.?|reg\b\.?)?\s*[:\-]?\s*([0-9A-Z]{15})\b",
    # Any label containing "date" ("Bill Date", "Journey Date").
    "bill_date": (r"(?i)\bdate\b[^:\n\d]{0,20}[:\-]?\s*"
                  r"(\d{4}-\d{2}-\d{2}|\d{1,2}[/\-]\d{1,2}[/\-]\d{4}|\d{1,2}[ \-][a-z]{3,9}[ \-]\d{4})"),
    "bill_time": r"(?i)\btime\b\s*[:\-]?\s*(\d{1,2}[:.]\d{2}(?:\s*[ap]\.?m\b\.?)?)",
}
_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%d-%B-%Y")
_TIME_FORMATS = ("%H:%M", "%I:%M%p")
_GREETING = r"(?i)\b(?:welcome|thank|thanks|hello|visit again)\b"
# Bill number under a looser label ("Token Number", "Folio Number"); needs a colon and a digit.
_BILL_NO_LOOSE = (r"(?im)^[ \t]*(?![^:\n]*\b(?:date|time|amount|total|charges|fare)\b)[^:\n]*"
                  r"\b(?:bill|invoice|receipt|ticket|token|folio|reference|ref)\b[^:\n]{0,15}:[ \t]*"
                  r"((?=[A-Z0-9\-/]*\d)[A-Z0-9\-/]+)[ \t]*$")
# A labelled number on its own line (the number may sit on the next line).
_AMOUNT_LINE = (r"(?im)^[ \t]*([A-Za-z][A-Za-z .()]*?)[ \t]*[:\-]?[ \t]*\n?[ \t]*(?:rs\.?|inr|₹)?[ \t]*"
                r"([\d,]+(?:\.\d{1,2})?)[ \t]*(?:/-)?[ \t]*$")
_TOTAL_LABEL = r"(?i)\b(?:total|payable|due|fare|final|amount)\b"
# Parts of a bill that are not its total. If any slips through, two values disagree and R1 asks.
_NOT_TOTAL = r"(?i)\b(?:sub|tax|gst|cgst|sgst|igst|qty|quantity|items?|discount|advance|balance|tip|round)\b"
_CATEGORIES = {
    "meal": r"restaurant|cafe|kitchen|dhaba|food|dine|lunch|dinner|breakfast|meal|coffee|dosa|thali",
    "cab": r"cab|taxi|ride|drop|pickup",
    "hotel": r"hotel|lodge|lodging|room|stay|nights?|inn|residency",
    "train": r"train|rail|railway|berth|pnr",
}


def _parse(raw: str, formats: tuple[str, ...]) -> datetime | None:
    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            pass
    return None  # impossible value such as 31/02 or 13:00 PM


def _unlabelled_vendor(text: str) -> str | None:
    """A first line with no label, number or document word is taken as the vendor's name."""
    lines = (line.strip(" *=-\t") for line in text.splitlines())
    first = next((line for line in lines if line and not re.search(_GREETING, line)), "")
    if first and not re.search(r"(?i):|\d|\b(?:receipt|invoice|bill|ticket|total)\b", first):
        return first
    return None


def _totals(text: str) -> set[float]:
    found = set()
    for label, number in re.findall(_AMOUNT_LINE, text):
        if re.search(_TOTAL_LABEL, label) and not re.search(_NOT_TOTAL, label) and number.strip(","):
            found.add(float(number.replace(",", "")))
    return found


def _category(text: str, vendor: str | None) -> str | None:
    """Read the bill body first; fall back to the vendor's name ("Hotel X" may sell lunch)."""
    body = text.replace(vendor, " ") if vendor else text
    for part in (body, vendor or ""):
        found = [c for c, words in _CATEGORIES.items() if re.search(rf"(?i)\b(?:{words})\b", part)]
        if found:
            return found[0] if len(found) == 1 else None
    return None


def _bill_date(raw: str, travel: tuple[date, date] | None) -> date | None:
    """Dates are read day-first. If month-first would also be valid and the day-first
    reading is outside the trip, the date is unclear."""
    parsed = _parse(raw, _DATE_FORMATS)
    if not parsed:
        return None
    day = parsed.date()
    either_way = re.match(r"\d{1,2}[/\-]\d{1,2}[/\-]", raw) and day.day <= 12 and day.day != day.month
    if either_way and travel and not travel[0] <= day <= travel[1]:
        return None
    return day


def extract_fields(text: str, travel: tuple[date, date] | None = None) -> dict:
    out: dict = {}
    for field, pattern in _PATTERNS.items():
        m = re.search(pattern, text)
        if m:
            out[field] = m.group(1).strip()

    if "bill_no" not in out and (m := re.search(_BILL_NO_LOOSE, text)):
        out["bill_no"] = m.group(1)

    vendor = out.get("vendor") or _unlabelled_vendor(text)
    if vendor:
        out["vendor"] = vendor
    category = _category(text, vendor)
    if category:
        out["category"] = category

    totals = _totals(text)
    if len(totals) == 1 and 0 < min(totals) < MAX_AMOUNT:  # conflicting totals are "unclear"
        out["amount"] = totals.pop()

    if "bill_date" in out:
        day = _bill_date(out.pop("bill_date"), travel)
        if day:
            out["bill_date"] = day.isoformat()
    if "bill_time" in out:
        raw = out.pop("bill_time").upper().replace(" ", "")
        raw = raw.replace("A.M", "AM").replace("P.M", "PM").rstrip(".").replace(".", ":")
        clock = _parse(raw, _TIME_FORMATS)
        if clock:
            out["bill_time"] = clock.strftime("%H:%M")
    return out


def read_bill(text: str, travel: tuple[date, date] | None = None) -> dict:
    """Patterns, cross-checked by the second reader when one is configured."""
    fields = extract_fields(text, travel)
    model = llm.read(text)
    if not model:
        return fields
    if len(_totals(text)) > 1:  # the bill contradicts itself; no reader may pick a side
        model.pop("amount", None)
    return llm.reconcile(fields, model, text, travel)


def fill_from_text(claim: Claim) -> Claim:
    """Fill empty claim fields from the bill text. Values typed on the form win."""
    if not claim.bill_text:
        return claim
    typed = claim.model_dump(exclude_unset=True, exclude_none=True)
    travel = (claim.travel_start, claim.travel_end) if claim.travel_start and claim.travel_end else None
    return Claim.model_validate({**read_bill(claim.bill_text, travel), **typed})
