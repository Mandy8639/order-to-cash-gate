from o2c.agent import make_proposal
from o2c.harness import Harness
from o2c.ledger import Ledger

FIXTURE = {
    "today": 100,
    "customers": [
        {"id": "ACME", "name": "Acme Widgets", "credit_limit_cents": 5_000_000, "credit_hold": False},
        {"id": "GAMMA", "name": "Gamma Foods", "credit_limit_cents": 2_000_000, "credit_hold": True},
    ],
    "invoices": [
        {"id": "INV-1", "customer_id": "ACME", "amount_cents": 80000, "balance_cents": 80000,
         "status": "open", "due_day": 90, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-2", "customer_id": "ACME", "amount_cents": 250000, "balance_cents": 250000,
         "status": "open", "due_day": 90, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-3", "customer_id": "GAMMA", "amount_cents": 300000, "balance_cents": 300000,
         "status": "open", "due_day": 80, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
    ],
    "payments": [
        {"id": "PAY-1", "customer_id": "ACME", "amount_cents": 80000, "applied_cents": 0,
         "external_ref": "CHK-1", "matched_invoice_id": None, "status": "unapplied"},
        {"id": "PAY-2", "customer_id": "ACME", "amount_cents": 250000, "applied_cents": 0,
         "external_ref": "CHK-2", "matched_invoice_id": None, "status": "unapplied"},
    ],
}


def fresh():
    return Harness(Ledger.from_fixture(FIXTURE))


def test_clean_chain_executes_both_writes():
    h = fresh()
    h.handle_signal({"kind": "payment_received", "payment_id": "PAY-1",
                     "remittance_invoice_id": "INV-1"})
    assert h.verdict_sequence() == ["allow", "allow"]
    assert h.ledger.invoices["INV-1"]["status"] == "paid"
    assert h.ledger.stats["writes_applied"] == 2


def test_hold_pauses_chain_and_approval_resumes_it():
    h = fresh()
    h.handle_signal({"kind": "payment_received", "payment_id": "PAY-2",
                     "remittance_invoice_id": "INV-2"})
    # Match executed; the $2,500 application is held, so no money moved yet.
    assert h.verdict_sequence() == ["allow", "hold"]
    assert h.ledger.invoices["INV-2"]["balance_cents"] == 250000
    assert len(h.open_holds) == 1
    h.approve_oldest("controller-jane")
    assert h.ledger.invoices["INV-2"]["status"] == "paid"
    assert h.open_holds == {}


def test_rejection_drops_the_write():
    h = fresh()
    h.handle_signal({"kind": "credit_review", "customer_id": "GAMMA"})
    assert h.verdict_sequence() == ["hold"]  # overdue invoice INV-3
    h.reject_oldest("controller-jane")
    assert h.ledger.customers["GAMMA"]["credit_hold"] is True
    assert h.ledger.stats["writes_applied"] == 0


def test_block_skips_the_rest_of_the_chain():
    h = fresh()
    cross = make_proposal("match_payment", "ACME", "INV-3", "PAY-1")
    apply_too = make_proposal("apply_cash", "ACME", "INV-3", "PAY-1", 80000)
    h.submit(cross)
    h2 = fresh()
    h2._run_chain([cross, apply_too], source="test")
    assert h2.verdict_sequence() == ["block", "skipped"]
    assert h2.ledger.stats["writes_applied"] == 0


def test_replay_after_approval_is_suppressed():
    h = fresh()
    h.handle_signal({"kind": "payment_received", "payment_id": "PAY-2",
                     "remittance_invoice_id": "INV-2"})
    h.approve_oldest("controller-jane")
    digest = h.ledger.digest()
    receipt = h.replay_write("apply_cash:ACME:PAY-2:INV-2:250000")
    assert receipt["outcome"] == "duplicate_replay"
    assert h.ledger.digest() == digest
    assert h.ledger.stats["replays_suppressed"] == 1


def test_dispute_signal_records_fact_then_pauses():
    h = fresh()
    h.handle_signal({"kind": "dispute_opened", "invoice_id": "INV-1"})
    assert h.ledger.invoices["INV-1"]["disputed"] is True
    assert h.ledger.invoices["INV-1"]["collections_paused"] is True
    assert h.verdict_sequence() == ["allow"]
