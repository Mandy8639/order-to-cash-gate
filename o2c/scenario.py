"""Scripted demo scenario for the dashboard snapshot.

A synthetic morning in one AR department. All customers, invoices, and
payments are invented; no ERP or customer system is involved. The morning
is deliberately messy: a duplicate remittance arrives, a remittance names
the wrong customer's invoice, a dispute lands mid-collections, a large
cash application waits for a person, and one write-off is rejected - so
the dashboard shows the harness deciding, not just the happy path.
"""

from __future__ import annotations

from .agent import make_proposal
from .harness import Harness
from .ledger import Ledger

FIXTURE = {
    "today": 100,
    "customers": [
        {"id": "NW", "name": "Northwind Grocers", "credit_limit_cents": 5_000_000, "credit_hold": False},
        {"id": "HB", "name": "Harbor Books", "credit_limit_cents": 1_000_000, "credit_hold": True},
        {"id": "PL", "name": "Peak Logistics", "credit_limit_cents": 2_000_000, "credit_hold": True},
    ],
    "invoices": [
        {"id": "INV-1001", "customer_id": "NW", "amount_cents": 84000, "balance_cents": 84000,
         "status": "open", "due_day": 92, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-1002", "customer_id": "NW", "amount_cents": 480000, "balance_cents": 480000,
         "status": "open", "due_day": 95, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-1003", "customer_id": "HB", "amount_cents": 640000, "balance_cents": 640000,
         "status": "open", "due_day": 96, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-1004", "customer_id": "HB", "amount_cents": 610000, "balance_cents": 610000,
         "status": "open", "due_day": 97, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-1005", "customer_id": "PL", "amount_cents": 300000, "balance_cents": 300000,
         "status": "open", "due_day": 80, "disputed": False, "collections_paused": False,
         "notices_sent": 0, "written_off_cents": 0},
        {"id": "INV-1006", "customer_id": "NW", "amount_cents": 6250, "balance_cents": 6250,
         "status": "open", "due_day": 55, "disputed": False, "collections_paused": False,
         "notices_sent": 1, "written_off_cents": 0},
        {"id": "INV-1007", "customer_id": "NW", "amount_cents": 90000, "balance_cents": 90000,
         "status": "open", "due_day": 70, "disputed": False, "collections_paused": False,
         "notices_sent": 1, "written_off_cents": 0},
        {"id": "INV-1008", "customer_id": "NW", "amount_cents": 90000, "balance_cents": 90000,
         "status": "open", "due_day": 60, "disputed": False, "collections_paused": False,
         "notices_sent": 2, "written_off_cents": 0},
    ],
    "payments": [
        {"id": "PAY-2001", "customer_id": "NW", "amount_cents": 84000, "applied_cents": 0,
         "external_ref": "CHK-9001", "matched_invoice_id": None, "status": "unapplied"},
        {"id": "PAY-2002", "customer_id": "NW", "amount_cents": 480000, "applied_cents": 0,
         "external_ref": "WIRE-4471", "matched_invoice_id": None, "status": "unapplied"},
        {"id": "PAY-2003", "customer_id": "NW", "amount_cents": 84000, "applied_cents": 0,
         "external_ref": "CHK-9001", "matched_invoice_id": None, "status": "unapplied"},
        {"id": "PAY-2004", "customer_id": "NW", "amount_cents": 40000, "applied_cents": 0,
         "external_ref": "CHK-9017", "matched_invoice_id": None, "status": "unapplied"},
    ],
}


def run_scenario() -> Harness:
    h = Harness(Ledger.from_fixture(FIXTURE))

    # 09:02 - an ordinary payment lands, exact remittance. Match and apply.
    h.handle_signal({"kind": "payment_received", "payment_id": "PAY-2001",
                     "remittance_invoice_id": "INV-1001"})

    # 09:05 - the same cheque arrives again under a second payment record
    # (bank feed redelivery). The match is blocked: the invoice is paid.
    h.handle_signal({"kind": "payment_received", "payment_id": "PAY-2003",
                     "remittance_invoice_id": "INV-1001"})

    # 09:11 - a large wire lands. Match allows; the $4,800 application is
    # above the approval threshold, so the chain holds for a person.
    h.handle_signal({"kind": "payment_received", "payment_id": "PAY-2002",
                     "remittance_invoice_id": "INV-1002"})
    # 09:26 - the controller approves; the write lands exactly once.
    hold_id = next(iter(h.open_holds))
    h.approve(hold_id, "controller-jane")
    # 09:27 - the job retries the approved write. The idempotency key
    # suppresses the replay; the balance does not move.
    h.replay_write("apply_cash:NW:PAY-2002:INV-1002:480000")

    # 09:40 - Northwind disputes INV-1007 (damaged goods). Collections
    # pause automatically. The overdue sweep then proposes nothing more
    # for it, and a hand-sent dunning notice is blocked by the gate.
    h.handle_signal({"kind": "dispute_opened", "invoice_id": "INV-1007"})
    h.handle_signal({"kind": "invoice_overdue", "invoice_id": "INV-1007"})
    h.submit(make_proposal("send_collections_notice", "NW", "INV-1007",
                           rationale="operator error: notice sent from a stale worklist"),
             source="operator")

    # 09:52 - a remittance names Peak Logistics' invoice on a Northwind
    # payment. The agent trusts the remittance; the gate blocks the match.
    h.handle_signal({"kind": "payment_received", "payment_id": "PAY-2004",
                     "remittance_invoice_id": "INV-1005"})

    # 10:05 - bad-debt review: the $62.50 balance is inside the
    # auto-approval limit and lands; the $900.00 balance holds, and the
    # controller rejects it (the customer is disputing a sister invoice,
    # so the balance stays open for now).
    h.handle_signal({"kind": "bad_debt_review", "invoice_id": "INV-1006"})
    h.handle_signal({"kind": "bad_debt_review", "invoice_id": "INV-1008"})
    hold_id = next(iter(h.open_holds))
    h.reject(hold_id, "controller-jane")

    # 10:20 - credit reviews. Harbor Books is over its limit (blocked);
    # Peak Logistics is inside its limit but overdue (hold, then approved).
    h.handle_signal({"kind": "credit_review", "customer_id": "HB"})
    h.handle_signal({"kind": "credit_review", "customer_id": "PL"})
    hold_id = next(iter(h.open_holds))
    h.approve(hold_id, "controller-jane")

    return h
