"""order-to-cash-gate: an agent harness for accounts-receivable work.

A simulated AR ledger, a scripted agent stand-in that proposes
order-to-cash actions, a deterministic gate in front of the irreversible
ones, and idempotent ledger writes so every write is safe to retry and
easy to review. Synthetic throughout; no ERP is connected.
"""
