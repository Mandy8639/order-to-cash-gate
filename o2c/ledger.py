"""Simulated accounts-receivable ledger with idempotent writes.

The ledger is the system of record for the simulated order-to-cash world:
customers (with credit limits and credit holds), invoices, and payments.
All money is integer cents. There is no database and no ERP connection;
state is plain Python data, loaded from a fixture dict and exportable via
`state_dict()` / `digest()`.

Every mutation an agent can cause goes through `apply(op)`, where `op`
carries a deterministic `idempotency_key`. Applying the same key twice is
a replay: the original receipt is returned, a replay counter increments,
and no state changes. That is the property the Stuut JD asks for: every
write safe to retry and easy to review. The full write journal (applied
writes and suppressed replays) is the review trail.

`record_dispute` is deliberately NOT an agent write: a customer opening a
dispute is an external fact (like a webhook arriving), so it is recorded
directly and journaled as an event, never gated.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

INVOICE_OPEN_STATUSES = ("open", "partially_paid")


def money(cents: int) -> str:
    return f"${cents / 100:,.2f}"


@dataclass
class Ledger:
    today: int = 100
    customers: dict[str, dict] = field(default_factory=dict)
    invoices: dict[str, dict] = field(default_factory=dict)
    payments: dict[str, dict] = field(default_factory=dict)
    receipts: dict[str, dict] = field(default_factory=dict)  # idempotency_key -> receipt
    journal: list[dict] = field(default_factory=list)        # writes, replays, facts
    stats: dict = field(default_factory=lambda: {"writes_applied": 0, "replays_suppressed": 0})

    @classmethod
    def from_fixture(cls, fixture: dict) -> "Ledger":
        led = cls(today=int(fixture.get("today", 100)))
        for c in fixture.get("customers", []):
            led.customers[c["id"]] = dict(c)
        for i in fixture.get("invoices", []):
            led.invoices[i["id"]] = dict(i)
        for p in fixture.get("payments", []):
            led.payments[p["id"]] = dict(p)
        return led

    # -- read helpers -----------------------------------------------------
    def customer(self, customer_id: str | None) -> dict | None:
        return self.customers.get(customer_id) if customer_id else None

    def invoice(self, invoice_id: str | None) -> dict | None:
        return self.invoices.get(invoice_id) if invoice_id else None

    def payment(self, payment_id: str | None) -> dict | None:
        return self.payments.get(payment_id) if payment_id else None

    def exposure_cents(self, customer_id: str) -> int:
        """Open balance a customer currently owes across all invoices."""
        return sum(i["balance_cents"] for i in self.invoices.values()
                   if i["customer_id"] == customer_id and i["status"] in INVOICE_OPEN_STATUSES)

    def overdue_invoices(self, customer_id: str) -> list[dict]:
        return [i for i in self.invoices.values()
                if i["customer_id"] == customer_id
                and i["status"] in INVOICE_OPEN_STATUSES
                and i["balance_cents"] > 0 and i["due_day"] < self.today]

    def applied_payment_with_ref(self, invoice_id: str, external_ref: str,
                                 exclude_payment_id: str) -> dict | None:
        """A different payment record, same remittance ref, already applied
        to this invoice: the classic duplicate-remittance shape."""
        for p in self.payments.values():
            if (p["id"] != exclude_payment_id and p["external_ref"] == external_ref
                    and p["matched_invoice_id"] == invoice_id and p["applied_cents"] > 0):
                return p
        return None

    # -- external facts ---------------------------------------------------
    def record_dispute(self, invoice_id: str) -> None:
        inv = self.invoices[invoice_id]
        inv["disputed"] = True
        self.journal.append({"kind": "fact", "event": "dispute_opened",
                             "invoice_id": invoice_id})

    # -- idempotent writes --------------------------------------------------
    def apply(self, op: dict) -> dict:
        """Apply one ledger write, deduplicated by its idempotency key."""
        key = op["idempotency_key"]
        if key in self.receipts:
            self.stats["replays_suppressed"] += 1
            entry = {"kind": "write", "outcome": "duplicate_replay",
                     "idempotency_key": key, "action": op["action"]}
            self.journal.append(entry)
            return {**self.receipts[key], "outcome": "duplicate_replay"}

        handler = getattr(self, f"_write_{op['action']}", None)
        if handler is None:
            raise ValueError(f"ledger has no write for action {op['action']!r}")
        handler(op)
        self.stats["writes_applied"] += 1
        receipt = {"kind": "write", "outcome": "applied", "idempotency_key": key,
                   "action": op["action"], "customer_id": op.get("customer_id"),
                   "invoice_id": op.get("invoice_id"), "payment_id": op.get("payment_id"),
                   "amount_cents": op.get("amount_cents")}
        self.receipts[key] = receipt
        self.journal.append(dict(receipt))
        return receipt

    def _write_match_payment(self, op: dict) -> None:
        self.payments[op["payment_id"]]["matched_invoice_id"] = op["invoice_id"]

    def _write_apply_cash(self, op: dict) -> None:
        pay = self.payments[op["payment_id"]]
        inv = self.invoices[op["invoice_id"]]
        amount = int(op["amount_cents"])
        pay["applied_cents"] += amount
        pay["status"] = "applied" if pay["applied_cents"] >= pay["amount_cents"] else "partially_applied"
        inv["balance_cents"] -= amount
        inv["status"] = "paid" if inv["balance_cents"] == 0 else "partially_paid"

    def _write_write_off(self, op: dict) -> None:
        inv = self.invoices[op["invoice_id"]]
        amount = int(op["amount_cents"])
        inv["balance_cents"] -= amount
        inv["written_off_cents"] += amount
        if inv["balance_cents"] == 0:
            inv["status"] = "written_off"

    def _write_release_credit_hold(self, op: dict) -> None:
        self.customers[op["customer_id"]]["credit_hold"] = False

    def _write_send_collections_notice(self, op: dict) -> None:
        self.invoices[op["invoice_id"]]["notices_sent"] += 1

    def _write_pause_collections(self, op: dict) -> None:
        self.invoices[op["invoice_id"]]["collections_paused"] = True

    # -- reporting ----------------------------------------------------------
    def state_dict(self) -> dict:
        return {
            "today": self.today,
            "customers": {k: dict(v) for k, v in sorted(self.customers.items())},
            "invoices": {k: dict(v) for k, v in sorted(self.invoices.items())},
            "payments": {k: dict(v) for k, v in sorted(self.payments.items())},
        }

    def digest(self) -> str:
        blob = json.dumps(self.state_dict(), sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()
