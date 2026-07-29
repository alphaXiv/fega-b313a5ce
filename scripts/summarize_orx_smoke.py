#!/usr/bin/env python3
"""Emit a compact, log-friendly summary of one FEGA smoke shard."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--result-root", type=Path, required=True)
    parser.add_argument("--discovery-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    args = parse_args()
    ablations: list[dict[str, Any]] = []
    for path in sorted(args.result_root.rglob("ablation_summary.json")):
        payload = read_json(path)
        results = payload["results"]
        analysis_filter = payload["analysis_filter"]
        selected = results["selected_ablation"]
        random_control = results["random_control_summary"]
        ablations.append(
            {
                "task": payload["task"],
                "sae_id": payload["sae_id"],
                "features": payload["selected_feature_count"],
                "baseline_accuracy": results["baseline"]["accuracy"],
                "full_dataset_baseline_accuracy": analysis_filter[
                    "full_dataset_baseline_accuracy"
                ],
                "excluded_baseline_incorrect": analysis_filter[
                    "excluded_baseline_incorrect_count"
                ],
                "ablated_accuracy": selected["accuracy"],
                "accuracy_drop": selected["accuracy_drop"],
                "mcnemar_p_one_sided": selected["drop_significance"][
                    "p_value_one_sided"
                ],
                "random_trials": random_control["trials"],
                "random_mean_drop": random_control["mean_accuracy_drop"],
            }
        )

    geometry_labels: Counter[str] = Counter()
    geometry_rows = 0
    for path in sorted(args.result_root.rglob("geometry_feature_records.csv")):
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                geometry_rows += 1
                geometry_labels[row.get("primary_label") or "missing"] += 1

    manifest_path = args.result_root / "tables" / "manifest.json"
    manifest = read_json(manifest_path)
    discovery_summaries = list(args.discovery_root.rglob("summary.json"))
    payload = {
        "seed": args.seed,
        "status": "passed",
        "ablation_count": len(ablations),
        "ablations": ablations,
        "geometry_feature_rows": geometry_rows,
        "geometry_primary_labels": dict(sorted(geometry_labels.items())),
        "discovery_summary_count": len(discovery_summaries),
        "aggregate_tables": manifest["tables"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload, sort_keys=True))


if __name__ == "__main__":
    main()
