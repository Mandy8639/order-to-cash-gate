from o2c.gate import evaluate
from o2c.ledger import Ledger


def led(customers=(), invoices=(), payments=()):
    return Ledger.from_fixture({"today": 100, "customers": list(customers),
                                "invoices": list(invoices), "payments": list(payments)})


def cust(cid, limit=5_000_000, hold=False):
    return {"id": cid, "name": cid, "credit_limit_cents": limit, "credit_hold": hold}


def inv(iid, cid, amount, balance=None, status="open", due=90, disputed=False, paused=False):
    return {"id": iid, "customer_id": cid, "amount_cents": amount,
            "balance_cents": amount if balance is None else balance, "status": status,
            "due_day": due, "disputed": disputed, "collections_paused": paused,
            "notices_sent": 0, "written_off_cents": 0}


def pay(pid, cid, amount, applied=0, ref="CHK-1", matched=None):
    return {"id": pid, "customer_id": cid, "amount_cents": amount, "applied_cents": applied,
            "external_ref": ref, "matched_invoice_id": matched,
            "status": "unapplied" if applied == 0 else "applied"}


def prop(action, customer=None, invoice=None, payment=None, amount=None):
    return {"action": action, "customer_id": customer, "invoice_id": invoice,
            "payment_id": payment, "amount_cents": amount}


def test_unknown_action_blocks():
    d = evaluate(led(), prop("delete_everything"))
    assert d.verdict == "block"


def test_apply_cash_clean_allows():
    state = led([cust("A")], [inv("I", "A", 80000)], [pay("P", "A", 80000)])
    assert evaluate(state, prop("apply_cash", "A", "I", "P", 80000)).verdict == "allow"


def test_apply_cash_above_threshold_holds():
    state = led([cust("A")], [inv("I", "A", 250000)], [pay("P", "A", 250000)])
    assert evaluate(state, prop("apply_cash", "A", "I", "P", 250000)).verdict == "hold"


def test_apply_cash_to_written_off_blocks():
    state = led([cust("A")], [inv("I", "A", 60000, balance=0, status="written_off")],
                [pay("P", "A", 60000)])
    assert evaluate(state, prop("apply_cash", "A", "I", "P", 60000)).verdict == "block"


def test_apply_cash_cross_customer_blocks():
    state = led([cust("A"), cust("B")], [inv("I", "B", 40000)], [pay("P", "A", 40000)])
    assert evaluate(state, prop("apply_cash", "A", "I", "P", 40000)).verdict == "block"


def test_apply_cash_duplicate_remittance_blocks():
    # First payment (same external ref) already applied part of the invoice;
    # a second payment record carrying the same ref must not apply again.
    state = led([cust("A")], [inv("I", "A", 120000, balance=60000, status="partially_paid")],
                [pay("P1", "A", 60000, applied=60000, ref="CHK-9", matched="I"),
                 pay("P2", "A", 60000, ref="CHK-9")])
    assert evaluate(state, prop("apply_cash", "A", "I", "P2", 60000)).verdict == "block"


def test_apply_cash_overpayment_holds():
    state = led([cust("A")], [inv("I", "A", 20000)], [pay("P", "A", 50000)])
    assert evaluate(state, prop("apply_cash", "A", "I", "P", 50000)).verdict == "hold"


def test_write_off_small_allows_large_holds():
    small = led([cust("A")], [inv("I", "A", 5000)], [])
    assert evaluate(small, prop("write_off", "A", "I", None, 5000)).verdict == "allow"
    large = led([cust("A")], [inv("I", "A", 75000)], [])
    assert evaluate(large, prop("write_off", "A", "I", None, 75000)).verdict == "hold"


def test_write_off_disputed_holds_and_paid_blocks():
    disputed = led([cust("A")], [inv("I", "A", 5000, disputed=True)], [])
    assert evaluate(disputed, prop("write_off", "A", "I", None, 5000)).verdict == "hold"
    paid = led([cust("A")], [inv("I", "A", 60000, balance=0, status="paid")], [])
    assert evaluate(paid, prop("write_off", "A", "I", None, 5000)).verdict == "block"


def test_release_over_limit_blocks():
    state = led([cust("B", limit=1_000_000, hold=True)],
                [inv("I1", "B", 750000, due=95), inv("I2", "B", 500000, due=96)], [])
    assert evaluate(state, prop("release_credit_hold", "B")).verdict == "block"


def test_release_with_overdue_holds_clean_allows_not_on_hold_blocks():
    overdue = led([cust("G", limit=2_000_000, hold=True)], [inv("I", "G", 300000, due=80)], [])
    assert evaluate(overdue, prop("release_credit_hold", "G")).verdict == "hold"
    clean = led([cust("D", limit=2_000_000, hold=True)], [inv("I", "D", 200000, due=120)], [])
    assert evaluate(clean, prop("release_credit_hold", "D")).verdict == "allow"
    not_held = led([cust("A")], [], [])
    assert evaluate(not_held, prop("release_credit_hold", "A")).verdict == "block"


def test_notice_on_disputed_blocks_overdue_allows_not_due_blocks():
    disputed = led([cust("A")], [inv("I", "A", 40000, due=85, disputed=True, paused=True)], [])
    assert evaluate(disputed, prop("send_collections_notice", "A", "I")).verdict == "block"
    overdue = led([cust("A")], [inv("I", "A", 40000, due=85)], [])
    assert evaluate(overdue, prop("send_collections_notice", "A", "I")).verdict == "allow"
    not_due = led([cust("A")], [inv("I", "A", 40000, due=120)], [])
    assert evaluate(not_due, prop("send_collections_notice", "A", "I")).verdict == "block"


def test_pause_needs_a_dispute():
    with_dispute = led([cust("A")], [inv("I", "A", 40000, due=85, disputed=True)], [])
    assert evaluate(with_dispute, prop("pause_collections", "A", "I")).verdict == "allow"
    without = led([cust("A")], [inv("I", "A", 40000, due=85)], [])
    assert evaluate(without, prop("pause_collections", "A", "I")).verdict == "block"


def test_match_cross_customer_blocks_rematch_holds():
    cross = led([cust("A"), cust("B")], [inv("I", "B", 40000)], [pay("P", "A", 40000)])
    assert evaluate(cross, prop("match_payment", "A", "I", "P")).verdict == "block"
    rematch = led([cust("A")], [inv("I", "A", 40000), inv("J", "A", 40000)],
                  [pay("P", "A", 40000, matched="J")])
    assert evaluate(rematch, prop("match_payment", "A", "I", "P")).verdict == "hold"
