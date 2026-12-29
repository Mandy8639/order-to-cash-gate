from o2c.ledger import Ledger

FIXTURE = {
    "today": 100,
    "customers": [{"id": "ACME", "name": "Acme Widgets", "credit_limit_cents": 5_000_000,
                   "credit_hold": False}],
    "invoices": [
        {"id": "INV-1", "customer_id": "ACME", "amount_cents": 80000, "balance_cents": 80000,
         "status": "open", "due_day": 90, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-2", "customer_id": "ACME", "amount_cents": 30000, "balance_cents": 30000,
         "status": "open", "due_day": 120, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
    ],
    "payments": [{"id": "PAY-1", "customer_id": "ACME", "amount_cents": 80000, "applied_cents": 0,
                  "external_ref": "CHK-1", "matched_invoice_id": None, "status": "unapplied"}],
}

APPLY_OP = {"idempotency_key": "apply_cash:ACME:PAY-1:INV-1:80000", "action": "apply_cash",
            "customer_id": "ACME", "payment_id": "PAY-1", "invoice_id": "INV-1",
            "amount_cents": 80000}


def test_apply_cash_moves_money_once():
    led = Ledger.from_fixture(FIXTURE)
    receipt = led.apply(dict(APPLY_OP))
    assert receipt["outcome"] == "applied"
    assert led.invoices["INV-1"]["balance_cents"] == 0
    assert led.invoices["INV-1"]["status"] == "paid"
    assert led.payments["PAY-1"]["applied_cents"] == 80000
    assert led.payments["PAY-1"]["status"] == "applied"
    assert led.stats["writes_applied"] == 1


def test_replay_with_same_key_changes_nothing():
    led = Ledger.from_fixture(FIXTURE)
    led.apply(dict(APPLY_OP))
    digest_after_first = led.digest()
    receipt = led.apply(dict(APPLY_OP))
    assert receipt["outcome"] == "duplicate_replay"
    assert led.digest() == digest_after_first
    assert led.stats["writes_applied"] == 1
    assert led.stats["replays_suppressed"] == 1


def test_partial_application_leaves_partial_states():
    led = Ledger.from_fixture(FIXTURE)
    op = dict(APPLY_OP, amount_cents=30000,
              idempotency_key="apply_cash:ACME:PAY-1:INV-1:30000")
    led.apply(op)
    assert led.invoices["INV-1"]["balance_cents"] == 50000
    assert led.invoices["INV-1"]["status"] == "partially_paid"
    assert led.payments["PAY-1"]["status"] == "partially_applied"


def test_exposure_and_overdue_helpers():
    led = Ledger.from_fixture(FIXTURE)
    assert led.exposure_cents("ACME") == 110000
    assert [i["id"] for i in led.overdue_invoices("ACME")] == ["INV-1"]


def test_record_dispute_is_a_fact_not_a_write():
    led = Ledger.from_fixture(FIXTURE)
    led.record_dispute("INV-1")
    assert led.invoices["INV-1"]["disputed"] is True
    assert led.stats["writes_applied"] == 0
    assert led.journal[-1]["kind"] == "fact"


def test_digest_changes_with_state():
    led = Ledger.from_fixture(FIXTURE)
    before = led.digest()
    led.apply(dict(APPLY_OP))
    assert led.digest() != before
