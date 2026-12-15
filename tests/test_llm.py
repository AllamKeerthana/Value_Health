import json
from datetime import date

import httpx

from app import llm
from app.extract import extract_fields, fill_from_text
from app.models import Claim

BILL = "Cedar Stay\nLodging\nRef HT-7\nDate: 05/12/2026\nYou owe 4500.00"


def use_model(monkeypatch, reply):
    for key in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.setenv(key, "test")
    monkeypatch.setattr(llm, "_ask", reply)


def answer(**fields):
    return lambda _text: f"```json\n{json.dumps(fields)}\n```"


def read(monkeypatch, **fields):
    use_model(monkeypatch, answer(**fields))
    return fill_from_text(Claim(employee_id="E1", bill_text=BILL))


def test_off_without_a_key():
    assert llm.read(BILL) is None


def test_model_fills_a_total_the_patterns_miss(monkeypatch):
    assert "amount" not in extract_fields(BILL)
    assert read(monkeypatch, amount=4500).amount == 4500


def test_invented_value_is_ignored(monkeypatch):
    assert read(monkeypatch, amount=999).amount is None


def test_invented_time_is_ignored():
    assert llm.reconcile({}, {"bill_time": "23:59"}, "Cab receipt\nTotal: 300", None) == {}
    assert llm.reconcile({}, {"bill_time": "22:15"}, "Cab\nTime: 10:15 PM", None) == {"bill_time": "22:15"}
    assert llm.reconcile({}, {"bill_time": "21:30"}, "Cab\nat 21.30 hrs", None) == {"bill_time": "21:30"}


def test_model_cannot_settle_conflicting_totals(monkeypatch):
    use_model(monkeypatch, answer(amount=500))
    c = fill_from_text(Claim(employee_id="E1", bill_text="Cafe\nTotal: 500\nTotal: 650"))
    assert c.amount is None


def test_long_rate_limit_gives_up_at_once(monkeypatch):
    calls = []

    def limited(*_a, **_kw):
        calls.append(1)
        return httpx.Response(429, headers={"retry-after": "900"}, request=httpx.Request("POST", "http://test"))

    for key in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.setenv(key, "test")
    monkeypatch.setattr(httpx, "post", limited)
    assert llm.read(BILL) is None and len(calls) == 1


def test_disagreement_leaves_the_field_empty(monkeypatch):
    c = read(monkeypatch, vendor="Lodging", bill_no="HT-7")
    assert c.vendor is None and c.bill_no == "HT-7"


def test_model_date_outside_the_trip_is_ignored():
    out = llm.reconcile({}, {"bill_date": "2026-05-12"}, BILL, (date(2026, 12, 4), date(2026, 12, 6)))
    assert "bill_date" not in out


def test_failed_call_falls_back_to_patterns(monkeypatch):
    def down(_text):
        raise httpx.ConnectError("offline")

    use_model(monkeypatch, down)
    assert fill_from_text(Claim(employee_id="E1", bill_text=BILL)).bill_no == "HT-7"
