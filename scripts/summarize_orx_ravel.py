#!/usr/bin/env python3
"""Emit a compact log summary for one replicated RAVEL/FEGA shard."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--result-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    feature_counts: list[int] = []
    for path in sorted(args.result_root.rglob("value_feature_summary.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        feature_counts.append(int(payload["value_like_feature_count"]))

    labels: Counter[str] = Counter()
    geometry_rows = 0
    for path in sorted(args.result_root.rglob("geometry_feature_records.csv")):
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                geometry_rows += 1
                labels[row.get("primary_label") or "missing"] += 1

    if len(feature_counts) != 1:
        raise RuntimeError(
            f"Expected one RAVEL value-feature summary, found {len(feature_counts)}"
        )
    if geometry_rows == 0:
        raise RuntimeError("RAVEL FEGA produced no geometry feature records")

    payload = {
        "seed": args.seed,
        "variant": args.variant,
        "status": "passed",
        "value_like_feature_count": feature_counts[0],
        "geometry_feature_rows": geometry_rows,
        "geometry_primary_labels": dict(sorted(labels.items())),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, sort_keys=True))


if __name__ == "__main__":
    main()
