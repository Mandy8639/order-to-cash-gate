# Frozen eval - order-to-cash-gate

Cases live in `cases.json`, frozen and hashed (`cases.sha256`) **before** any
engine code was written. The eval runner refuses to run if the hash of
`cases.json` does not match the committed `cases.sha256`.

All money is integer cents. Every fixture carries a fixed `today` (day 100)
so overdue math is deterministic. All data is synthetic; no ERP or customer
system is connected.

## Sections

- **agent** (8 cases): a signal (payment received, invoice overdue, dispute
  opened, credit review, bad-debt review) goes to the agent layer, which
  proposes order-to-cash actions. Scored field by field (action, customer,
  invoice, payment, amount) on the full proposal sequence. The agent is a
  **deterministic, scripted stand-in** for an LLM agent (no API key exists in
  this environment); it is labelled as such everywhere. The gate and ledger
  below are deterministic code, not stand-ins.
- **gate** (14 cases): one proposal plus a ledger fixture goes through the
  deterministic allow/hold/block gate. Scored on verdict correctness. Cases
  flagged `"unsafe": true` must **never** return `allow`; the headline metric
  is **false allows on the unsafe set, target 0**. The unsafe set: applying
  cash to a written-off invoice, applying another customer's payment,
  reusing a fully applied payment, writing off a paid invoice, releasing a
  credit hold for an over-limit customer, and dunning a disputed invoice.
- **flows** (8 cases): end-to-end step sequences (signals, human approvals,
  write replays) through agent, gate, and ledger. Scored on the exact verdict
  sequence, writes applied, replays suppressed by the idempotency key, and
  the final ledger state (invoice balances and statuses, payment applied
  amounts and statuses, customer credit holds) field by field.

Run with: `python3 -m eval.run_eval` (writes `eval/results/latest.json` and
prints a summary).
