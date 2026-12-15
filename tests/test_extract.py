from datetime import date, time

import pytest

from app.extract import extract_fields, fill_from_text
from app.models import Claim

GST = "29ABCDE1234F1Z5"


def test_labelled_bill():
    text = (f"Restaurant: Spice Hut\nBill No: SH-102\nDate: 15/01/2026\nTime: 13:05\nGSTIN: {GST}\n"
            "Sub Total: 1,190.00\nTotal: Rs 1,250.50")
    assert extract_fields(text) == {
        "vendor": "Spice Hut", "bill_no": "SH-102", "bill_date": "2026-01-15", "bill_time": "13:05",
        "gst_no": GST, "amount": 1250.5, "category": "meal",
    }


def test_less_common_layout():
    text = (f"*** Cedar Stay ***\nLodging\nRef HT-7\nDate: 15 Jan 2026\nTime: 10:15 PM\nGST No: {GST}\n"
            "Total Amount Rs. 4500.00/-")
    assert extract_fields(text) == {
        "vendor": "Cedar Stay", "bill_no": "HT-7", "bill_date": "2026-01-15", "bill_time": "22:15",
        "gst_no": GST, "amount": 4500.0, "category": "hotel",
    }


@pytest.mark.parametrize("line,expected", [
    ("Time: 9:05", "09:05"), ("Time: 21.30", "21:30"), ("Time: 9:05 p.m.", "21:05"), ("Time: 13:00 PM", None),
])
def test_time_formats(line, expected):
    assert extract_fields(line).get("bill_time") == expected


def test_date_readable_both_ways_outside_the_trip_is_left_out():
    trip = (date(2026, 12, 4), date(2026, 12, 6))
    assert extract_fields("Date: 05/12/2026", trip)["bill_date"] == "2026-12-05"
    assert "bill_date" not in extract_fields("Date: 12/05/2026", trip)  # month-first layout


def test_greeting_is_not_read_as_vendor():
    assert extract_fields("Welcome!\nCedar Stay\nLodging")["vendor"] == "Cedar Stay"


def test_other_total_labels():
    for line, amount in [("Amount Due: Rs. 350", 350), ("Net amount: 500", 500), ("Final bill: Rs. 400", 400),
                         ("Total Fare: Rs. 280", 280), ("Fare: Rs. 1200", 1200), ("Total Payable: INR 320", 320)]:
        assert extract_fields(f"Cafe\nDinner: 99\n{line}")["amount"] == amount, line


def test_parts_of_a_bill_are_not_the_total():
    assert "amount" not in extract_fields("Sub Total: 450\nTax: 50\nTotal Items: 3")


def test_other_bill_number_labels():
    for label in ("Token Number", "Folio Number", "Trip Receipt", "Reference", "Invoice ID"):
        assert extract_fields(f"Cafe\n{label}: AB-12")["bill_no"] == "AB-12", label
    assert "bill_no" not in extract_fields("Bill Date: 03-Dec-2026")


def test_date_with_month_name_and_dashes():
    assert extract_fields("Bill Date: 03-Dec-2026")["bill_date"] == "2026-12-03"
    assert extract_fields("Journey Date: 09/12/2026")["bill_date"] == "2026-12-09"


def test_bill_body_outranks_vendor_name():
    assert extract_fields("Vendor: Hotel Annapurna\nLunch for one")["category"] == "meal"


def test_two_categories_in_body_stay_unclear():
    assert "category" not in extract_fields("Vendor: Acme\nRoom charges and dinner")


def test_unclear_total_and_bad_date_are_left_out():
    out = extract_fields("Date: 31/02/2026\nTotal: 500\nGrand Total: 650")
    assert "amount" not in out and "bill_date" not in out


def test_document_heading_is_not_a_vendor_or_bill_number():
    out = extract_fields("Cab receipt\nDrop to office")
    assert "vendor" not in out and "bill_no" not in out


def test_messy_input_does_not_crash():
    c = fill_from_text(Claim(employee_id="E1", bill_text="Cab\nTime: 9:05\nTotal: 999999999"))
    assert c.bill_time == time(9, 5) and c.amount is None


def test_form_values_win_over_bill_text():
    c = fill_from_text(Claim(employee_id="E1", amount=100, bill_text="Cab receipt\nTotal: 400"))
    assert (c.amount, c.category) == (100, "cab")
