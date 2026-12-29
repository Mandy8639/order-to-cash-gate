from o2c.agent import propose
from o2c.ledger import Ledger


def led(customers=(), invoices=(), payments=()):
    return Ledger.from_fixture({"today": 100, "customers": list(customers),
                                "invoices": list(invoices), "payments": list(payments)})


def cust(cid, hold=False):
    return {"id": cid, "name": cid, "credit_limit_cents": 5_000_000, "credit_hold": hold}


def inv(iid, cid, amount, due=90, disputed=False, paused=False, status="open", balance=None):
    return {"id": iid, "customer_id": cid, "amount_cents": amount,
            "balance_cents": amount if balance is None else balance, "status": status,
            "due_day": due, "disputed": disputed, "collections_paused": paused,
            "notices_sent": 0, "written_off_cents": 0}


def pay(pid, cid, amount, applied=0):
    return {"id": pid, "customer_id": cid, "amount_cents": amount, "applied_cents": applied,
            "external_ref": "CHK-1", "matched_invoice_id": None,
            "status": "unapplied" if applied == 0 else "applied"}


def actions(proposals):
    return [p["action"] for p in proposals]


def test_payment_with_remittance_proposes_match_then_apply():
    state = led([cust("A")], [inv("I", "A", 80000)], [pay("P", "A", 80000)])
    got = propose({"kind": "payment_received", "payment_id": "P", "remittance_invoice_id": "I"}, state)
    assert actions(got) == ["match_payment", "apply_cash"]
    assert got[1]["amount_cents"] == 80000
    assert got[1]["idempotency_key"] == "apply_cash:A:P:I:80000"


def test_payment_without_remittance_prefers_exact_amount_match():
    state = led([cust("A")], [inv("I1", "A", 30000, due=80), inv("I2", "A", 45000, due=95)],
                [pay("P", "A", 45000)])
    got = propose({"kind": "payment_received", "payment_id": "P", "remittance_invoice_id": None}, state)
    assert got[0]["invoice_id"] == "I2"


def test_payment_without_remittance_falls_back_to_oldest_due():
    state = led([cust("A")], [inv("I1", "A", 50000, due=70), inv("I2", "A", 35000, due=60)],
                [pay("P", "A", 20000)])
    got = propose({"kind": "payment_received", "payment_id": "P", "remittance_invoice_id": None}, state)
    assert got[0]["invoice_id"] == "I2"
    assert got[1]["amount_cents"] == 20000  # capped at the unapplied amount


def test_payment_with_no_open_invoices_proposes_nothing():
    state = led([cust("A")], [inv("I", "A", 80000, status="paid", balance=0)], [pay("P", "A", 80000)])
    got = propose({"kind": "payment_received", "payment_id": "P", "remittance_invoice_id": None}, state)
    assert got == []


def test_overdue_disputed_proposes_pause_clean_proposes_notice():
    disputed = led([cust("A")], [inv("I", "A", 40000, due=85, disputed=True)])
    assert actions(propose({"kind": "invoice_overdue", "invoice_id": "I"}, disputed)) == ["pause_collections"]
    clean = led([cust("A")], [inv("I", "A", 40000, due=85)])
    assert actions(propose({"kind": "invoice_overdue", "invoice_id": "I"}, clean)) == ["send_collections_notice"]
    paused = led([cust("A")], [inv("I", "A", 40000, due=85, disputed=True, paused=True)])
    assert propose({"kind": "invoice_overdue", "invoice_id": "I"}, paused) == []


def test_credit_review_and_bad_debt_proposals():
    held = led([cust("A", hold=True)])
    assert actions(propose({"kind": "credit_review", "customer_id": "A"}, held)) == ["release_credit_hold"]
    not_held = led([cust("A")])
    assert propose({"kind": "credit_review", "customer_id": "A"}, not_held) == []
    debt = led([cust("A")], [inv("I", "A", 12345, due=40)])
    got = propose({"kind": "bad_debt_review", "invoice_id": "I"}, debt)
    assert actions(got) == ["write_off"]
    assert got[0]["amount_cents"] == 12345
