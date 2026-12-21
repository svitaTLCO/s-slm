#!/usr/bin/env python3
"""
Summarise all Jev gate benchmark runs into a single comparison matrix.

Reads every benchmarks/judge_bench/results/agg_*.json and prints, per model:
per-gate accuracy / false-accept / false-reject / Brier / ECE, the OVERALL gate
agreement, and latency p50/p95. This is the Phase-2 selection table.

Pure standard library.

Usage:  python compare_runs.py [--tag jevos jevk5 laya rizzo]
"""

import argparse
import json
import glob
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "benchmarks" / "judge_bench" / "results"

GATES = ["reference_integrity", "spec_compliance", "no_scope_creep", "code_quality"]


def load(tag):
    p = RESULTS / f"agg_{tag}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text())


def f(x, nd=3):
    return f"{x:.{nd}f}" if isinstance(x, (int, float)) else "-"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tags", nargs="*", help="run tags (default: all agg_*.json)")
    args = ap.parse_args()

    if args.tags:
        tags = args.tags
    else:
        tags = sorted(Path(p).name[4:-5] for p in glob.glob(str(RESULTS / "agg_*.json")))

    rows = []
    for t in tags:
        d = load(t)
        if d is None:
            print(f"[skip {t}: no agg_{t}.json]")
            continue
        rows.append((t, d))

    if not rows:
        print("no runs found")
        return

    # header
    col = 26
    print()
    print(f"{'gate':22s} " + "".join(f"{t[:col]:>{col}} " for t, _ in rows))
    print("-" * (22 + col * len(rows) + len(rows)))

    # per gate: acc / falseAcc / falseRej / Brier / ECE
    for gate in GATES:
        cells = []
        for t, d in rows:
            m = d["aggregates"]["per_gate"].get(gate, {})
            if m.get("n", 0) == 0:
                cells.append(f"{'(n=0)':>{col}} ")
                continue
            b = f" B={m['brier']:.2f}" if "brier" in m else ""
            cells.append(f"{m['accuracy']:.2f}/FA{m['false_accept_rate']:.2f}/FR{m['false_reject_rate']:.2f}{b:>8}" .rjust(col) + " ")
        print(f"{gate:22s} " + "".join(cells))

    # overall
    cells = []
    for t, d in rows:
        o = d["aggregates"]["overall"]
        cells.append(f"{o['accuracy']:.2f}/FA{o['false_accept_rate']:.2f}/FR{o['false_reject_rate']:.2f}".rjust(col) + " ")
    print(f"{'OVERALL gate match':22s} " + "".join(cells))

    # latency
    cells = []
    for t, d in rows:
        lt = d["aggregates"]["latency"]
        if lt.get("n"):
            cells.append(f"p50 {lt['p50_ms']:.0f}ms p95 {lt['p95_ms']:.0f}ms".rjust(col) + " ")
        else:
            cells.append(f"{'-':>{col}} ")
    print(f"{'latency (4-gate batch)':22s} " + "".join(cells))

    # raw mean probability separation (spec + scope): does the model discriminate?
    print()
    print("Separation check (mean P(accept) for objectively-passing vs failing rows):")
    print(f"{'gate':22s} " + "".join(f"{t[:col]:>{col}} " for t, _ in rows))
    for gate in ["spec_compliance", "no_scope_creep"]:
        cells = []
        for t, d in rows:
            raw = RESULTS / f"raw_{t}.jsonl"
            ds = REPO / "benchmarks" / "judge_bench" / "gate_dataset.jsonl"
            if not raw.exists():
                cells.append(f"{'-':>{col}} ")
                continue
            rows_ = [json.loads(l) for l in ds.read_text().splitlines() if l.strip()]
            res = [json.loads(l) for l in raw.read_text().splitlines() if l.strip()]
            labkey = {"code_quality": "quality_proxy"}.get(gate, gate)
            pos, neg = [], []
            for r, row in zip(res, rows_):
                p = r["answers"].get(gate)
                y = row["labels"].get(labkey)
                if p is None or y is None or isinstance(p, dict):
                    continue
                (pos if y else neg).append(p)
            mp = sum(pos) / len(pos) if pos else float("nan")
            mn = sum(neg) / len(neg) if neg else float("nan")
            if pos and neg:
                cells.append(f"{mp:.2f} vs {mn:.2f} (gap {mp-mn:+.2f})".rjust(col) + " ")
            elif pos:
                cells.append(f"{mp:.2f} (all-true)".rjust(col) + " ")
            else:
                cells.append(f"{'-':>{col}} ")
        print(f"{gate:22s} " + "".join(cells))


if __name__ == "__main__":
    main()
