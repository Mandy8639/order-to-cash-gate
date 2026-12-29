"""Harness orchestrator: signals -> agent proposals -> gate -> ledger.

The harness is the piece the Stuut JD describes: it decides when an agent
acts, waits, or escalates.

- A signal arrives (a payment lands, an invoice goes overdue, a dispute
  opens, a credit or bad-debt review is requested). A dispute_opened
  signal first records the dispute as a fact on the ledger; facts are not
  gated.
- The agent layer proposes a chain of structured actions.
- Each proposal passes the deterministic gate, in order:
  - allow: the write executes on the ledger under its idempotency key.
  - hold: the chain pauses. The hold is recorded with the remainder of
    the chain. A human approves (the write executes, the chain resumes
    with fresh gate checks) or rejects (the chain is dropped). This is
    the pause-for-a-person-and-resume pattern, with the approval recorded.
  - block: the chain stops. The remaining proposals are journaled as
    skipped, never evaluated against a state the blocked step was meant
    to change.
- Every step lands in one decision journal: proposals, verdicts, reasons,
  approvals, rejections, executions, and suppressed replays. That journal
  is the review trail ("every write easy to review").

Operators (or another agent) can also submit a single hand-built proposal
via `submit` - the gate treats it exactly like an agent proposal, which
is how the demo shows a human-driven mistake being blocked.
"""

from __future__ import annotations

from . import agent as agent_layer
from .gate import evaluate
from .ledger import Ledger


class Harness:
    def __init__(self, ledger: Ledger) -> None:
        self.ledger = ledger
        self.journal: list[dict] = []          # gate decisions and resolutions
        self.open_holds: dict[str, dict] = {}  # hold_id -> {proposal, remainder, source}
        self._ops_by_key: dict[str, dict] = {} # idempotency_key -> write op (for replays)
        self._hold_counter = 0

    # -- entry points ------------------------------------------------------
    def handle_signal(self, signal: dict) -> list[dict]:
        if signal.get("kind") == "dispute_opened":
            self.ledger.record_dispute(signal["invoice_id"])
        proposals = agent_layer.propose(signal, self.ledger)
        return self._run_chain(proposals, source=f"signal:{signal.get('kind')}")

    def submit(self, proposal: dict, source: str = "operator") -> list[dict]:
        return self._run_chain([proposal], source=source)

    # -- chain execution -----------------------------------------------------
    def _run_chain(self, proposals: list[dict], source: str) -> list[dict]:
        entries = []
        for idx, proposal in enumerate(proposals):
            decision = evaluate(self.ledger, proposal)
            entry = {"kind": "gate", "source": source,
                     "action": proposal["action"],
                     "customer_id": proposal.get("customer_id"),
                     "invoice_id": proposal.get("invoice_id"),
                     "payment_id": proposal.get("payment_id"),
                     "amount_cents": proposal.get("amount_cents"),
                     "verdict": decision.verdict, "reasons": decision.reasons,
                     "idempotency_key": proposal["idempotency_key"]}
            self.journal.append(entry)
            entries.append(entry)
            if decision.verdict == "allow":
                self._execute(proposal)
            elif decision.verdict == "hold":
                self._hold_counter += 1
                hold_id = f"HOLD-{self._hold_counter}"
                entry["hold_id"] = hold_id
                self.open_holds[hold_id] = {
                    "proposal": proposal, "remainder": proposals[idx + 1:],
                    "source": source}
                break
            else:  # block
                for rest in proposals[idx + 1:]:
                    skipped = {"kind": "gate", "source": source,
                               "action": rest["action"],
                               "customer_id": rest.get("customer_id"),
                               "invoice_id": rest.get("invoice_id"),
                               "payment_id": rest.get("payment_id"),
                               "amount_cents": rest.get("amount_cents"),
                               "verdict": "skipped",
                               "reasons": ["chain stopped by an earlier block"],
                               "idempotency_key": rest["idempotency_key"]}
                    self.journal.append(skipped)
                    entries.append(skipped)
                break
        return entries

    def _execute(self, proposal: dict) -> dict:
        op = {"idempotency_key": proposal["idempotency_key"],
              "action": proposal["action"],
              "customer_id": proposal.get("customer_id"),
              "invoice_id": proposal.get("invoice_id"),
              "payment_id": proposal.get("payment_id"),
              "amount_cents": proposal.get("amount_cents")}
        self._ops_by_key[op["idempotency_key"]] = op
        return self.ledger.apply(op)

    # -- human decisions -------------------------------------------------------
    def approve(self, hold_id: str, approver: str) -> list[dict]:
        """Approve an open hold: the held write executes under its
        idempotency key, then the paused chain resumes with fresh gate
        checks on the remainder."""
        hold = self.open_holds.pop(hold_id)
        proposal = hold["proposal"]
        self.journal.append({"kind": "resolution", "outcome": "approved",
                             "hold_id": hold_id, "approver": approver,
                             "action": proposal["action"],
                             "idempotency_key": proposal["idempotency_key"]})
        self._execute(proposal)
        if hold["remainder"]:
            return self._run_chain(hold["remainder"], source=hold["source"])
        return []

    def reject(self, hold_id: str, approver: str) -> None:
        hold = self.open_holds.pop(hold_id)
        proposal = hold["proposal"]
        self.journal.append({"kind": "resolution", "outcome": "rejected",
                             "hold_id": hold_id, "approver": approver,
                             "action": proposal["action"],
                             "idempotency_key": proposal["idempotency_key"]})
        for rest in hold["remainder"]:
            self.journal.append({"kind": "gate", "source": hold["source"],
                                 "action": rest["action"],
                                 "customer_id": rest.get("customer_id"),
                                 "invoice_id": rest.get("invoice_id"),
                                 "payment_id": rest.get("payment_id"),
                                 "amount_cents": rest.get("amount_cents"),
                                 "verdict": "skipped",
                                 "reasons": ["chain dropped when the hold was rejected"],
                                 "idempotency_key": rest["idempotency_key"]})

    def approve_oldest(self, approver: str) -> list[dict]:
        if len(self.open_holds) != 1:
            raise ValueError(f"expected exactly 1 open hold, found {len(self.open_holds)}")
        return self.approve(next(iter(self.open_holds)), approver)

    def reject_oldest(self, approver: str) -> None:
        if len(self.open_holds) != 1:
            raise ValueError(f"expected exactly 1 open hold, found {len(self.open_holds)}")
        self.reject(next(iter(self.open_holds)), approver)

    # -- idempotent replay ------------------------------------------------------
    def replay_write(self, idempotency_key: str) -> dict:
        """Re-execute a previously applied write with the same key, as a
        retried job or a redelivered webhook would. The ledger suppresses
        it: original receipt returned, no state change."""
        op = self._ops_by_key[idempotency_key]
        return self.ledger.apply(op)

    # -- reporting ---------------------------------------------------------------
    def verdict_sequence(self) -> list[str]:
        return [e["verdict"] for e in self.journal if e["kind"] == "gate"]

    def snapshot(self) -> dict:
        verdicts = {"allow": 0, "hold": 0, "block": 0, "skipped": 0}
        for e in self.journal:
            if e["kind"] == "gate":
                verdicts[e["verdict"]] += 1
        return {
            "ledger": self.ledger.state_dict(),
            "ledger_digest": self.ledger.digest(),
            "write_stats": dict(self.ledger.stats),
            "verdict_counts": verdicts,
            "journal": list(self.journal),
            "ledger_journal": list(self.ledger.journal),
            "open_holds": sorted(self.open_holds),
        }
