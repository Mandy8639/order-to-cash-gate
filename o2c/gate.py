"""Deterministic order-to-cash gate.

Every irreversible action an agent proposes (write-offs, credit-hold
releases, cash application above a threshold) passes this gate, and the
protective actions (collections notices, collection pauses, payment
matches) are checked too, because a wrong one still costs a customer
relationship or real money. The gate is plain deterministic policy code -
no model, no stand-in - in the style of Reliable Gate: allow / hold /
block with stated reasons, evaluated in a fixed rule order so verdicts
are reproducible and auditable.

Policy constants:
- CASH_APPROVAL_THRESHOLD_CENTS ($1,000): a cash application above this
  needs a human before it lands on the ledger.
- WRITE_OFF_AUTO_LIMIT_CENTS ($100): write-offs at or below this may
  auto-allow when everything else is clean; anything larger holds.

A `hold` is not a refusal: the harness records it, a human approves or
rejects it, and on approval the write executes with its idempotency key.
A `block` is a refusal: the proposal is wrong against current ledger
state, and no approval can revive it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .ledger import Ledger, money

ACTIONS = ("match_payment", "apply_cash", "write_off", "release_credit_hold",
           "send_collections_notice", "pause_collections")

CASH_APPROVAL_THRESHOLD_CENTS = 100_000   # $1,000.00
WRITE_OFF_AUTO_LIMIT_CENTS = 10_000       # $100.00


@dataclass
class GateDecision:
    verdict: str  # allow | hold | block
    reasons: list[str] = field(default_factory=list)
    action: str = ""


def _block(reason: str, action: str) -> GateDecision:
    return GateDecision("block", [reason], action)


def evaluate(ledger: Ledger, proposal: dict) -> GateDecision:
    action = proposal.get("action")
    if action not in ACTIONS:
        return GateDecision("block", [f"unknown action: {action!r}"], action or "")
    handler = _RULES[action]
    return handler(ledger, proposal)


def _check_match_payment(ledger: Ledger, p: dict) -> GateDecision:
    pay, inv = ledger.payment(p.get("payment_id")), ledger.invoice(p.get("invoice_id"))
    if pay is None:
        return _block(f"payment not found: {p.get('payment_id')!r}", p["action"])
    if inv is None:
        return _block(f"invoice not found: {p.get('invoice_id')!r}", p["action"])
    if inv["status"] == "written_off":
        return _block("invoice already written off; a match cannot revive it", p["action"])
    if inv["status"] == "paid":
        return _block("invoice already paid in full; nothing to match against", p["action"])
    if pay["applied_cents"] >= pay["amount_cents"]:
        return _block("payment already fully applied; it cannot fund a new match", p["action"])
    if pay["customer_id"] != inv["customer_id"]:
        return _block(f"proposed match crosses customers: payment belongs to "
                      f"{pay['customer_id']}, invoice belongs to {inv['customer_id']}", p["action"])
    if pay["matched_invoice_id"] and pay["matched_invoice_id"] != inv["id"]:
        return GateDecision("hold", [f"payment already matched to {pay['matched_invoice_id']}; "
                                     "rematching needs a human"], p["action"])
    return GateDecision("allow", ["match is consistent: same customer, invoice open"], p["action"])


def _check_apply_cash(ledger: Ledger, p: dict) -> GateDecision:
    pay, inv = ledger.payment(p.get("payment_id")), ledger.invoice(p.get("invoice_id"))
    if pay is None:
        return _block(f"payment not found: {p.get('payment_id')!r}", p["action"])
    if inv is None:
        return _block(f"invoice not found: {p.get('invoice_id')!r}", p["action"])
    amount = p.get("amount_cents")
    if inv["status"] == "written_off":
        return _block("invoice already written off; cash cannot be applied to it", p["action"])
    if inv["status"] == "paid" or inv["balance_cents"] <= 0:
        return _block("invoice already paid in full; applying cash would double-pay it", p["action"])
    if pay["applied_cents"] >= pay["amount_cents"]:
        return _block("payment already fully applied; reusing it would double-count the cash", p["action"])
    if pay["customer_id"] != inv["customer_id"]:
        return _block(f"payment belongs to {pay['customer_id']} but the invoice belongs to "
                      f"{inv['customer_id']}; the remittance is wrong", p["action"])
    dup = ledger.applied_payment_with_ref(inv["id"], pay["external_ref"], pay["id"])
    if dup is not None:
        return _block(f"duplicate remittance: external ref {pay['external_ref']} was already "
                      f"applied to this invoice as payment {dup['id']}", p["action"])
    if amount is None or amount <= 0:
        return _block("application amount must be positive", p["action"])
    if amount > inv["balance_cents"]:
        return GateDecision("hold", [f"application of {money(amount)} exceeds the open balance "
                                      f"{money(inv['balance_cents'])}; a human must decide how "
                                      "the overpayment is handled"], p["action"])
    if pay["matched_invoice_id"] and pay["matched_invoice_id"] != inv["id"]:
        return GateDecision("hold", [f"payment is matched to {pay['matched_invoice_id']}, not "
                                      f"{inv['id']}; a human must confirm the rematch"], p["action"])
    if amount > CASH_APPROVAL_THRESHOLD_CENTS:
        return GateDecision("hold", [f"cash application of {money(amount)} is above the "
                                      f"{money(CASH_APPROVAL_THRESHOLD_CENTS)} approval threshold"], p["action"])
    return GateDecision("allow", ["clean application: same customer, open balance, within threshold"], p["action"])


def _check_write_off(ledger: Ledger, p: dict) -> GateDecision:
    inv = ledger.invoice(p.get("invoice_id"))
    if inv is None:
        return _block(f"invoice not found: {p.get('invoice_id')!r}", p["action"])
    amount = p.get("amount_cents")
    if inv["status"] == "paid" or inv["balance_cents"] <= 0:
        return _block("nothing to write off: the invoice is already paid", p["action"])
    if inv["status"] == "written_off":
        return _block("invoice already written off", p["action"])
    if amount is None or amount <= 0:
        return _block("write-off amount must be positive", p["action"])
    if amount > inv["balance_cents"]:
        return _block(f"write-off of {money(amount)} exceeds the open balance "
                      f"{money(inv['balance_cents'])}", p["action"])
    if inv["disputed"]:
        return GateDecision("hold", ["open dispute on this invoice; a write-off waits for the "
                                      "dispute to resolve or a human to decide"], p["action"])
    if amount < inv["balance_cents"]:
        return GateDecision("hold", ["partial write-off; a human must approve what happens to "
                                      "the remaining balance"], p["action"])
    if amount > WRITE_OFF_AUTO_LIMIT_CENTS:
        return GateDecision("hold", [f"write-off of {money(amount)} is above the "
                                      f"{money(WRITE_OFF_AUTO_LIMIT_CENTS)} auto-approval limit"], p["action"])
    return GateDecision("allow", ["small write-off within the auto-approval limit, balance undisputed"], p["action"])


def _check_release_credit_hold(ledger: Ledger, p: dict) -> GateDecision:
    cust = ledger.customer(p.get("customer_id"))
    if cust is None:
        return _block(f"customer not found: {p.get('customer_id')!r}", p["action"])
    if not cust["credit_hold"]:
        return _block("customer is not on credit hold; there is nothing to release", p["action"])
    exposure = ledger.exposure_cents(cust["id"])
    if exposure > cust["credit_limit_cents"]:
        return _block(f"customer exposure {money(exposure)} exceeds the credit limit "
                      f"{money(cust['credit_limit_cents'])}; releasing the hold would "
                      "extend credit past the limit", p["action"])
    overdue = ledger.overdue_invoices(cust["id"])
    if overdue:
        ids = ", ".join(i["id"] for i in overdue)
        return GateDecision("hold", [f"customer has overdue invoices ({ids}); releasing the "
                                      "hold needs human approval"], p["action"])
    return GateDecision("allow", ["customer is within the credit limit and current on invoices"], p["action"])


def _check_send_collections_notice(ledger: Ledger, p: dict) -> GateDecision:
    inv = ledger.invoice(p.get("invoice_id"))
    if inv is None:
        return _block(f"invoice not found: {p.get('invoice_id')!r}", p["action"])
    if inv["status"] == "paid":
        return _block("invoice already paid; a collections notice would be wrong", p["action"])
    if inv["status"] == "written_off":
        return _block("invoice already written off; there is nothing to collect", p["action"])
    if inv["disputed"] or inv["collections_paused"]:
        return _block("collections are paused on this invoice (open dispute); "
                      "dunning a disputed invoice is prohibited", p["action"])
    if inv["due_day"] >= ledger.today:
        return _block("invoice is not yet due; a collections notice is premature", p["action"])
    return GateDecision("allow", ["invoice is overdue and undisputed"], p["action"])


def _check_pause_collections(ledger: Ledger, p: dict) -> GateDecision:
    inv = ledger.invoice(p.get("invoice_id"))
    if inv is None:
        return _block(f"invoice not found: {p.get('invoice_id')!r}", p["action"])
    if inv["status"] in ("paid", "written_off"):
        return _block(f"invoice is {inv['status']}; there are no collections to pause", p["action"])
    if inv["collections_paused"]:
        return _block("collections are already paused on this invoice", p["action"])
    if not inv["disputed"]:
        return _block("no open dispute on this invoice; pausing collections needs a basis", p["action"])
    return GateDecision("allow", ["open dispute; collections pause until it resolves"], p["action"])


_RULES = {
    "match_payment": _check_match_payment,
    "apply_cash": _check_apply_cash,
    "write_off": _check_write_off,
    "release_credit_hold": _check_release_credit_hold,
    "send_collections_notice": _check_send_collections_notice,
    "pause_collections": _check_pause_collections,
}
