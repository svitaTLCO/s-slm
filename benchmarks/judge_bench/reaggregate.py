#!/usr/bin/env python3
"""Re-derive agg_<tag>.json from an already-scored raw_<tag>.jsonl.

Use when the dataset labels change after a batch has already run (e.g. a
flake-tolerance fix to gate_dataset.jsonl). aggregate() reads the objective
labels from the dataset at compute time, so re-aggregating an existing raw
file against the corrected dataset yields the corrected per-gate metrics with
no re-inference.

The raw file must be in dataset row order (judge_bench writes it that way).
Latency is preserved from the raw file; only the label-dependent metrics
change.

Usage:
  python reaggregate.py --tag jevos
  python reaggregate.py --tag laya-zero
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
DATASET = HERE / "gate_dataset.jsonl"

import judge_bench as jb  # noqa: E402  (same dir; reuse its aggregate())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--noul-threshold", type=float, default=jb.DEFAULT_NOUL_T)
    ap.add_argument("--score-threshold", type=float, default=jb.DEFAULT_SCORE_T)
    ap.add_argument("--extra-body", default=None)
    args = ap.parse_args()

    raw_path = RESULTS / f"raw_{args.tag}.jsonl"
    if not raw_path.exists():
        raise SystemExit(f"missing {raw_path}")

    dataset = [json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip()]
    results = [json.loads(l) for l in raw_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(results) != len(dataset):
        print(f"  NOTE: raw has {len(results)} rows, dataset {len(dataset)}", flush=True)

    # errors = rows with no measured elapsed time (inference failed)
    errors = sum(1 for r in results if r.get("elapsed_ms") is None)

    agg = jb.aggregate(results, dataset, args.noul_threshold, args.score_threshold)

    # recover the endpoint/model from any prior agg so the header stays stable
    prev = RESULTS / f"agg_{args.tag}.json"
    endpoint = model_name = None
    extra_body = None
    if prev.exists():
        try:
            p = json.loads(prev.read_text(encoding="utf-8"))
            endpoint = p.get("endpoint")
            model_name = p.get("model_name")
            extra_body = p.get("extra_body")
        except json.JSONDecodeError:
            pass

    out = {
        "tag": args.tag,
        "endpoint": endpoint,
        "model_name": model_name,
        "dataset": str(DATASET),
        "n_rows": len(dataset),
        "errors": errors,
        "noul_threshold": args.noul_threshold,
        "score_threshold": args.score_threshold,
        "extra_body": extra_body,
        "aggregates": agg,
        "reaggregated": True,
    }
    prev.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"re-aggregated {args.tag}: errors={errors} -> {prev}", flush=True)
    ov = agg["overall"]
    print(f"  overall acc={ov['accuracy']:.3f} FA={ov['false_accept_rate']:.3f} "
          f"FR={ov['false_reject_rate']:.3f}", flush=True)
    for gate in jb.ALL_GATES:
        m = agg["per_gate"][gate]
        print(f"  {gate:20s} acc={m['accuracy']:.3f} FA={m['false_accept_rate']:.3f} "
              f"FR={m['false_reject_rate']:.3f} n={m['n']}", flush=True)


if __name__ == "__main__":
    main()
