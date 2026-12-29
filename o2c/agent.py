"""Agent layer: proposes order-to-cash actions from signals.

HONEST LABEL: this is a deterministic, scripted stand-in for an LLM agent
(ordered rules over structured signals; no LLM API key is available in
this environment). It is labelled a stand-in in the code, the eval, the
README, and the demo. The gate and the ledger are real deterministic code,
not stand-ins.

The design point the stand-in demonstrates: the agent proposes, the gate
disposes. The agent trusts its inputs the way a real agent trusts a
remittance advice - if the remittance names an invoice, it proposes that
match even when the invoice belongs to another customer or is already
paid. Catching that is the gate's job, not the agent's cleverness. Safety
lives in the harness, which is exactly the Stuut JD's framing: "the tools,
structured outputs, guardrails and human approvals that decide when an
agent acts, waits or escalates."

Signals are structured events from the AR world:
- payment_received {payment_id, remittance_invoice_id|null}
- invoice_overdue {invoice_id}
- dispute_opened {invoice_id}   (the dispute fact is recorded by the
  harness before the agent sees the signal; the agent reacts to it)
- credit_review {customer_id}
- bad_debt_review {invoice_id}

Each proposal is a structured dict: action, customer_id, invoice_id,
payment_id, amount_cents, plus a deterministic idempotency_key the ledger
write will carry, and a short rationale for the review trail.
"""

from __future__ import annotations

from .ledger import Ledger

CLASSIFIER = "scripted-stand-in (deterministic rules, not an LLM)"


def make_proposal(action: str, customer_id: str | None = None,
                  invoice_id: str | None = None, payment_id: str | None = None,
                  amount_cents: int | None = None, rationale: str = "") -> dict:
    key = ":".join([action, customer_id or "-", payment_id or "-",
                    invoice_id or "-", str(amount_cents) if amount_cents is not None else "-"])
    return {"action": action, "customer_id": customer_id, "invoice_id": invoice_id,
            "payment_id": payment_id, "amount_cents": amount_cents,
            "idempotency_key": key, "proposed_by": "ar-agent (scripted stand-in)",
            "rationale": rationale}


def propose(signal: dict, ledger: Ledger) -> list[dict]:
    """Return the proposal chain for one signal (possibly empty)."""
    kind = signal.get("kind")
    if kind == "payment_received":
        return _payment_received(signal, ledger)
    if kind == "invoice_overdue":
        return _invoice_overdue(signal, ledger)
    if kind == "dispute_opened":
        inv = ledger.invoice(signal.get("invoice_id"))
        if inv and not inv["collections_paused"]:
            return [make_proposal("pause_collections", inv["customer_id"], inv["id"],
                                  rationale="a dispute is open; collections must pause")]
        return []
    if kind == "credit_review":
        cust = ledger.customer(signal.get("customer_id"))
        if cust and cust["credit_hold"]:
            return [make_proposal("release_credit_hold", cust["id"],
                                  rationale="credit review requested for a customer on hold")]
        return []
    if kind == "bad_debt_review":
        inv = ledger.invoice(signal.get("invoice_id"))
        if inv and inv["status"] in ("open", "partially_paid") and inv["balance_cents"] > 0:
            return [make_proposal("write_off", inv["customer_id"], inv["id"],
                                  amount_cents=inv["balance_cents"],
                                  rationale="bad-debt review flagged this balance as uncollectible")]
        return []
    return []


def _payment_received(signal: dict, ledger: Ledger) -> list[dict]:
    pay = ledger.payment(signal.get("payment_id"))
    if pay is None or pay["applied_cents"] >= pay["amount_cents"]:
        return []
    unapplied = pay["amount_cents"] - pay["applied_cents"]

    target = None
    remittance = signal.get("remittance_invoice_id")
    if remittance:
        # The agent trusts the remittance advice. If the named invoice is
        # another customer's, or already settled, the gate must catch it.
        target = ledger.invoice(remittance)
        if target is None:
            return []
    else:
        open_invoices = [i for i in ledger.invoices.values()
                         if i["customer_id"] == pay["customer_id"]
                         and i["status"] in ("open", "partially_paid")
                         and i["balance_cents"] > 0]
        if not open_invoices:
            return []
        exact = [i for i in open_invoices if i["balance_cents"] == unapplied]
        pool = exact if exact else open_invoices
        target = sorted(pool, key=lambda i: (i["due_day"], i["id"]))[0]

    amount = min(unapplied, target["balance_cents"])
    proposals = []
    if pay["matched_invoice_id"] != target["id"]:
        proposals.append(make_proposal(
            "match_payment", pay["customer_id"], target["id"], pay["id"],
            rationale="remittance advice" if remittance else "amount and due-date matching"))
    # The apply is proposed even when the computed amount is 0 (the named
    # invoice is already settled): the agent proposes what the remittance
    # implies, and the gate - not the agent - stops it. Keeping the agent
    # naive here is deliberate; see the module docstring.
    proposals.append(make_proposal(
        "apply_cash", pay["customer_id"], target["id"], pay["id"], amount,
        rationale="apply the matched payment to the open balance"))
    return proposals


def _invoice_overdue(signal: dict, ledger: Ledger) -> list[dict]:
    inv = ledger.invoice(signal.get("invoice_id"))
    if inv is None or inv["status"] not in ("open", "partially_paid"):
        return []
    if inv["disputed"]:
        if not inv["collections_paused"]:
            return [make_proposal("pause_collections", inv["customer_id"], inv["id"],
                                  rationale="overdue sweep found an open dispute; pause, do not dun")]
        return []
    return [make_proposal("send_collections_notice", inv["customer_id"], inv["id"],
                          rationale="invoice is overdue and undisputed")]
