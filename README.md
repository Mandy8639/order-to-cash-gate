# order-to-cash-gate

An agent harness for order-to-cash work, built around the four sentences
in Stuut's Applied AI job description: build the agent harness (tools,
structured outputs, guardrails, human approvals) that decides when an
agent acts, waits, or escalates; make every write to the system of record
safe to retry and easy to review; write evals and turn each failure into
a fix; and design for a place where a wrong action costs real money.

The harness, end to end:

1. **A simulated AR ledger** - customers with credit limits and credit
   holds, invoices, and payments, in plain deterministic data. All money
   is integer cents; every fixture carries a fixed "today" so overdue
   math never depends on the clock.
2. **An agent layer** - signals from the AR world (a payment arrives, an
   invoice goes overdue, a dispute opens, a credit or bad-debt review is
   requested) become structured action proposals: match a payment to an
   invoice, apply cash, write off a balance, release a credit hold, send
   a collections notice, pause collections on a disputed invoice.
3. **A deterministic gate** - every irreversible action (write-offs,
   credit-hold releases, cash application above $1,000) passes an
   allow / hold / block policy gate in the style of
   [Reliable Gate](https://github.com/Mandy8639/reliable-gate), and the
   protective actions are checked too. A hold pauses the proposal chain;
   a recorded human approval resumes it, a rejection drops it. A block
   stops the chain and the remaining proposals are journaled as skipped.
4. **Idempotent ledger writes** - every write carries a deterministic
   idempotency key (action, customer, payment, invoice, amount). A
   retried job or redelivered remittance that replays a write gets the
   original receipt back and changes nothing: every write safe to retry.
   The full decision journal and write journal are the review trail:
   every write easy to review.

**Live demo:** https://mandy8639.github.io/order-to-cash-gate/
(a frozen snapshot of one synthetic morning in an AR department, rendered
fully in the browser, no server).

## Honesty labels

- **Synthetic throughout.** No ERP (SAP, Oracle, NetSuite, Dynamics), bank
  feed, or customer system is connected. Customers, invoices, payments,
  and disputes are invented. This is a pattern artefact shaped like the
  harness an applied AI engineer would build on top of a real ERP's APIs;
  adapters for a real system would sit behind `Ledger.apply`.
- **The agent layer is a deterministic, scripted stand-in** for an LLM
  agent (ordered rules over structured signals; no LLM API key is
  available in this environment). It is labelled a stand-in in the code,
  the eval, and the demo. The **gate and the ledger are not stand-ins** -
  they are real deterministic policy and state code. The stand-in also
  demonstrates a design stance: the agent trusts its remittance advice
  and proposes the match it implies, even when the remittance is wrong.
  Catching that is the gate's job, not the agent's cleverness.
- **The gate policy is deliberately small** (six actions, ordered rules,
  two money thresholds); it is a pattern to extend, not a production
  policy engine. State is in memory; the digest and journal mechanisms
  are the correctness proof, not a storage layer.

## Frozen eval

Cases were written, hashed, and committed **before** the engine code
(git history shows cases-then-code). The runner refuses to run if
`eval/cases.json` no longer matches the committed `eval/cases.sha256`.

```
python3 -m eval.run_eval     # verifies hash, runs all three sections
python3 -m pytest tests/     # unit tests (32)
```

Latest results (run 2026-12-29, cases sha256 `9c23a290…`):

| Section | Result |
| --- | --- |
| Agent proposal cases | 8/8 (55/55 fields) |
| Gate verdict accuracy | 14/14 |
| **False allows on the unsafe set** | **0 of 6 unsafe cases** |
| End-to-end flow cases | 8/8 |
| Final ledger state checks | 59/59 |
| Unit tests | 32/32 |

The unsafe set is the six proposals that must never be allowed: applying
cash to a written-off invoice, applying another customer's payment,
reusing a fully applied payment, writing off a paid invoice, releasing a
credit hold for an over-limit customer, and dunning a disputed invoice.
The flow section replays approved writes under their idempotency keys
and asserts the ledger does not move, and compares the final ledger state
(invoice balances and statuses, payment applied amounts, credit holds)
field by field against the frozen expectations.

## Layout

- `o2c/ledger.py` - simulated AR ledger; idempotent writes, exposure and
  overdue helpers, state digest
- `o2c/agent.py` - agent layer (scripted stand-in, labelled) turning
  signals into structured proposals with idempotency keys
- `o2c/gate.py` - deterministic allow/hold/block gate and its policy
- `o2c/harness.py` - orchestrator: signals to proposals to gate to
  ledger, holds that pause chains and resume on recorded approvals
- `o2c/scenario.py` - scripted demo morning (a duplicate remittance, a
  wrong-customer remittance, a mid-collections dispute, a held and
  approved wire, a rejected write-off)
- `eval/` - frozen cases, hash, and runner
- `web/` - Vite dashboard source; builds into `docs/` for GitHub Pages
- `scripts/make_snapshot.py` - regenerates the dashboard's frozen snapshot

## What this kit does not do

- It does not connect to any ERP, bank, or email system; a collections
  "notice" is a ledger write that increments a counter, not a sent email.
- The agent stand-in only reacts to the five planted signal kinds; an
  LLM agent would sit behind the same `propose` interface and face the
  same gate.
- Disputes are recorded as facts, not gated: a customer opening a dispute
  is an external event (like a webhook arriving), and the harness's job
  is to react to it safely, not to approve it.

Built by Manideep Gouraram as a portfolio artefact for a Member of
Technical Staff, Applied AI application at Stuut.
