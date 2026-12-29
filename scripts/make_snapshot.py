"""Generate the dashboard's frozen snapshot.

Runs the scripted demo scenario through the harness and pairs the result
with the frozen-eval summary. Writes the same JSON to web/src/data.json
(bundled at build time) and web/public/snapshot.json (copied to docs/ by
Vite and fetched at runtime, with the bundled copy as fallback).

Usage: python3 scripts/make_snapshot.py   (run the frozen eval first)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from o2c.scenario import run_scenario  # noqa: E402


def main() -> int:
    eval_path = ROOT / "eval" / "results" / "latest.json"
    if not eval_path.exists():
        raise SystemExit("eval/results/latest.json missing - run: python3 -m eval.run_eval")
    eval_results = json.loads(eval_path.read_text())

    snap = run_scenario().snapshot()
    data = {
        "meta": {
            "title": "order-to-cash-gate",
            "honesty": ("Synthetic demo. No ERP, bank feed, or customer system is "
                        "connected; every customer, invoice, and payment is invented "
                        "and the whole morning runs locally in your browser."),
            "agent_note": ("Agent layer: deterministic scripted stand-in for an LLM "
                           "agent (no API key in this environment). The gate and the "
                           "ledger are deterministic policy and state code."),
        },
        "eval": {
            "cases_sha256": eval_results["cases_sha256"],
            "agent_cases": f"{eval_results['agent']['cases_correct']}/{eval_results['agent']['total']}",
            "agent_fields": f"{eval_results['agent']['fields_correct']}/{eval_results['agent']['fields_total']}",
            "gate_verdicts": f"{eval_results['gate']['verdict_correct']}/{eval_results['gate']['total']}",
            "gate_false_allows": eval_results["gate"]["false_allows"],
            "gate_unsafe_cases": eval_results["gate"]["unsafe_cases"],
            "flow_cases": f"{eval_results['flows']['cases_correct']}/{eval_results['flows']['total']}",
            "flow_checks": f"{eval_results['flows']['checks_correct']}/{eval_results['flows']['checks_total']}",
        },
        "scenario": snap,
    }
    blob = json.dumps(data, indent=2)
    (ROOT / "web" / "src" / "data.json").write_text(blob)
    (ROOT / "web" / "public" / "snapshot.json").write_text(blob)
    print("snapshot written:",
          f"verdicts {snap['verdict_counts']}, writes {snap['write_stats']},",
          f"open holds {snap['open_holds']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
