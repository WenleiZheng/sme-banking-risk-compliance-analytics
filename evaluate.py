"""Score each rule against the scenarios the generator injects, over many seeds.

This measures whether the rules catch the patterns they were written for and how
often they also fire on random background traffic. It says nothing about
performance on real transactions.
"""

from __future__ import annotations

import json
from pathlib import Path

import generate_data
import run_risk_pipeline

SEEDS = range(100, 150)
OUTPUT = Path(__file__).resolve().parent / "outputs" / "evaluation.json"


def evaluate(seeds=SEEDS) -> dict:
    counts = {kind: {"tp": 0, "fp": 0, "fn": 0} for kind in generate_data.SCENARIOS}
    for seed in seeds:
        conn = generate_data.build(":memory:", seed)
        run_risk_pipeline.run_rules(conn)
        for kind, tally in counts.items():
            truth = {
                row[0]
                for row in conn.execute(
                    "SELECT customer_id FROM injected_scenarios WHERE alert_type = ?", (kind,)
                )
            }
            flagged = {
                row[0]
                for row in conn.execute(
                    "SELECT customer_id FROM risk_alerts WHERE alert_type = ?", (kind,)
                )
            }
            tally["tp"] += len(truth & flagged)
            tally["fp"] += len(flagged - truth)
            tally["fn"] += len(truth - flagged)
        conn.close()

    for tally in counts.values():
        flagged = tally["tp"] + tally["fp"]
        tally["precision"] = round(tally["tp"] / flagged, 3) if flagged else None
        tally["recall"] = round(tally["tp"] / (tally["tp"] + tally["fn"]), 3)
    return {"seeds": len(seeds), "rules": counts}


def main() -> None:
    result = evaluate()
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
