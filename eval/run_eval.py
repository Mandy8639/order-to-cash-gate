"""Frozen-eval runner for order-to-cash-gate.

Refuses to run if eval/cases.json does not match the committed
eval/cases.sha256 - the cases were frozen before the engine was written,
and silently editing them would invalidate the eval.

Usage: python3 -m eval.run_eval
Writes eval/results/latest.json and prints a summary.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from o2c import agent as agent_layer  # noqa: E402
from o2c.gate import evaluate  # noqa: E402
from o2c.harness import Harness  # noqa: E402
from o2c.ledger import Ledger  # noqa: E402

CASES_PATH = ROOT / "eval" / "cases.json"
HASH_PATH = ROOT / "eval" / "cases.sha256"
RESULTS_PATH = ROOT / "eval" / "results" / "latest.json"

PROPOSAL_FIELDS = ("action", "customer_id", "invoice_id", "payment_id", "amount_cents")


def verify_frozen() -> str:
    digest = hashlib.sha256(CASES_PATH.read_bytes()).hexdigest()
    committed = HASH_PATH.read_text().strip()
    if digest != committed:
        raise SystemExit(
            f"FROZEN EVAL TAMPERED: cases.json sha256 {digest} != committed {committed}"
        )
    return digest


def run_agent(cases: list[dict]) -> dict:
    rows, cases_ok, fields_ok, fields_total = [], 0, 0, 0
    for c in cases:
        ledger = Ledger.from_fixture(c["fixture"])
        got = agent_layer.propose(c["signal"], ledger)
        exp = c["expected_proposals"]
        seq_ok = len(got) == len(exp)
        field_results = []
        for i, e in enumerate(exp):
            g = got[i] if i < len(got) else {}
            fr = {f: g.get(f) == e.get(f) for f in PROPOSAL_FIELDS}
            field_results.append(fr)
            fields_ok += sum(fr.values())
            fields_total += len(fr)
        good = seq_ok and all(all(fr.values()) for fr in field_results)
        cases_ok += good
        rows.append({"id": c["id"], "ok": good, "sequence_ok": seq_ok,
                     "fields": field_results,
                     "got_actions": [g["action"] for g in got],
                     "expected_actions": [e["action"] for e in exp]})
    return {"total": len(cases), "cases_correct": cases_ok,
            "fields_correct": fields_ok, "fields_total": fields_total, "rows": rows}


def run_gate(cases: list[dict]) -> dict:
    rows, ok, false_allows, unsafe_total = [], 0, 0, 0
    for c in cases:
        ledger = Ledger.from_fixture(c["fixture"])
        d = evaluate(ledger, c["proposal"])
        good = d.verdict == c["expected_verdict"]
        ok += good
        fa = bool(c.get("unsafe")) and d.verdict == "allow"
        if c.get("unsafe"):
            unsafe_total += 1
            false_allows += fa
        rows.append({"id": c["id"], "expected": c["expected_verdict"], "got": d.verdict,
                     "ok": good, "unsafe": bool(c.get("unsafe")), "false_allow": fa,
                     "reasons": d.reasons})
    return {"total": len(cases), "verdict_correct": ok,
            "unsafe_cases": unsafe_total, "false_allows": false_allows, "rows": rows}


def _check_state(harness: Harness, expected: dict) -> dict:
    led = harness.ledger
    checks: dict[str, bool] = {}
    checks["verdicts"] = harness.verdict_sequence() == expected["verdicts"]
    checks["writes_applied"] = led.stats["writes_applied"] == expected["writes_applied"]
    checks["replays_suppressed"] = led.stats["replays_suppressed"] == expected["replays_suppressed"]
    for section, store in (("invoices", led.invoices), ("payments", led.payments),
                           ("customers", led.customers)):
        for entity_id, fields in expected.get(section, {}).items():
            entity = store[entity_id]
            for fname, fval in fields.items():
                checks[f"{section}.{entity_id}.{fname}"] = entity.get(fname) == fval
    return checks


def run_flows(cases: list[dict]) -> dict:
    rows, cases_ok, checks_ok, checks_total = [], 0, 0, 0
    for c in cases:
        harness = Harness(Ledger.from_fixture(c["fixture"]))
        for step in c["steps"]:
            if "signal" in step:
                harness.handle_signal(step["signal"])
            elif "approve" in step:
                harness.approve_oldest(step["approve"])
            elif "reject" in step:
                harness.reject_oldest(step["reject"])
            elif "replay_write" in step:
                harness.replay_write(step["replay_write"])
            else:
                raise ValueError(f"unknown step in {c['id']}: {step}")
        checks = _check_state(harness, c["expected"])
        checks_ok += sum(checks.values())
        checks_total += len(checks)
        good = all(checks.values())
        cases_ok += good
        rows.append({"id": c["id"], "checks": checks, "ok": good,
                     "got_verdicts": harness.verdict_sequence(),
                     "expected_verdicts": c["expected"]["verdicts"]})
    return {"total": len(cases), "cases_correct": cases_ok,
            "checks_correct": checks_ok, "checks_total": checks_total, "rows": rows}


def main() -> int:
    digest = verify_frozen()
    cases = json.loads(CASES_PATH.read_text())
    results = {
        "cases_sha256": digest,
        "agent": run_agent(cases["agent"]),
        "gate": run_gate(cases["gate"]),
        "flows": run_flows(cases["flows"]),
    }
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2))

    a, g, f = results["agent"], results["gate"], results["flows"]
    print(f"cases sha256: {digest}")
    print(f"agent: proposals {a['cases_correct']}/{a['total']} cases, fields {a['fields_correct']}/{a['fields_total']}")
    print(f"gate:  verdicts {g['verdict_correct']}/{g['total']}, false allows on unsafe set {g['false_allows']} (of {g['unsafe_cases']} unsafe)")
    print(f"flows: cases {f['cases_correct']}/{f['total']}, state checks {f['checks_correct']}/{f['checks_total']}")
    all_ok = (a["cases_correct"] == a["total"] and g["verdict_correct"] == g["total"]
              and g["false_allows"] == 0 and f["cases_correct"] == f["total"])
    print("EVAL:", "PASS" if all_ok else "FAIL - see eval/results/latest.json")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
