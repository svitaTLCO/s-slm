#!/usr/bin/env python3
"""
Collect Rizzo Flow native option_logits for the gate dataset, in the row
format `rizzo calibrate` consumes (LabeledLogits: {type, logits, label_index}).

Queries the native `POST /v1/decisions` endpoint (NOT /v1/systemone, which
reduces the answer to the accepted value and drops the raw logits), converts
each gate question to its native schema, and writes one JSONL row per
(row, gate):

    boolean gates (reference_integrity, spec_compliance, no_scope_creep)
        {"type": "boolean", "logits": [logits["true"], logits["false"]],
         "label_index": 0 if label else 1}          # slot order: true, false
    score gate (code_quality)
        {"type": "score", "logits": [logits["0"], ..., logits["3"]],
         "label_index": 3 if quality_proxy else 0}  # 4-level rubric, slot order

Rows are only emitted where the objective label is not None (the 6 HTML
candidates carry no reference_integrity label).

By default the 36-row train split is used for the fit and the 18-row holdout
split is written separately, so the fitted temperatures are judged on rows
they never saw (same split build_laya_finetune.py produced, seed 20261215).

Usage:
    python collect_rizzo_logits.py --endpoint http://host.docker.internal:8017/v1/decisions \
        [--api-key KEY] [--timeout 600]
    -> results/rizzo_logits_train.jsonl   (for `rizzo calibrate`)
    -> results/rizzo_logits_holdout.jsonl
"""

import argparse
import json
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "benchmarks" / "judge_bench" / "results"
DATASET = REPO / "benchmarks" / "judge_bench" / "gate_dataset.jsonl"

BOGUS = "reference_integrity"  # keep ordering stable, alphabetical by qid below
GATES = ["reference_integrity", "spec_compliance", "no_scope_creep"]
SCORE_GATE = "code_quality"


def http_post(url, payload, api_key=None, timeout=600):
    headers = {"Content-Type": "application/json", "User-Agent": "rizzo-logits/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def to_native(questions):
    """Gate wire questions -> Rizzo native schema (shared-mode request)."""
    native = {}
    for qid, q in questions.items():
        n = {"instructions": q["instructions"],
             "policy": {"allow_abstain": False}}
        if q["type"] == "noul":
            n["type"] = "boolean"
            crit = q.get("criteria") or {}
            if crit.get("true") is not None:
                n["true_description"] = "Yes. " + str(crit["true"])
            if crit.get("false") is not None:
                n["false_description"] = "No. " + str(crit["false"])
        elif q["type"] == "score":
            n["type"] = "score"
            n["levels"] = [str(l) for l in q["criteria"]]
        else:
            raise ValueError(f"{qid}: unsupported type {q['type']}")
        native[qid] = n
    return native


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", required=True,
                    help="native /v1/decisions URL (not /v1/systemone)")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    rows = [json.loads(l) for l in DATASET.read_text().splitlines() if l.strip()]
    # same 30% stratified holdout as build_laya_finetune.py (seed 20261215)
    import random
    pos = [r for r in rows if r["labels"].get("spec_compliance") is True]
    neg = [r for r in rows if r["labels"].get("spec_compliance") is False]
    rng = random.Random(20261215)
    rng.shuffle(pos)
    rng.shuffle(neg)
    n_eval = max(1, int(round(len(pos) * 0.30)))
    holdout_set = set(pos[:n_eval]) | set(neg[:n_eval])
    holdout_ids = {id(r) for r in holdout_set}

    out = {"train": [], "holdout": []}
    errors = 0
    for i, row in enumerate(rows):
        payload = {"state": row["state"], "questions": to_native(row["questions"]),
                   "mode": "shared"}
        try:
            data = http_post(args.endpoint, payload, args.api_key, args.timeout)
        except Exception as exc:  # noqa: BLE001
            errors += 1
            print(f"  ERR {row['id']}: {exc}", flush=True)
            continue
        answers = data.get("answers", {})
        bucket = "holdout" if id(row) in holdout_ids else "train"
        for gate in GATES:
            lab = row["labels"].get(gate)
            a = answers.get(gate)
            if lab is None or not isinstance(a, dict):
                continue
            lg = a.get("option_logits", {})
            if "true" not in lg or "false" not in lg:
                raise SystemExit(f"{row['id']}/{gate}: missing boolean logits {sorted(lg)}")
            out[bucket].append({"type": "boolean",
                                "logits": [lg["true"], lg["false"]],
                                "label_index": 0 if lab else 1})
        a = answers.get(SCORE_GATE)
        lab = row["labels"].get("quality_proxy")
        if lab is not None and isinstance(a, dict):
            lg = a.get("option_logits", {})
            levels = [str(k) for k in sorted(lg, key=lambda k: int(k))]
            if levels != ["0", "1", "2", "3"]:
                raise SystemExit(f"{row['id']}/{SCORE_GATE}: levels {levels}")
            out[bucket].append({"type": "score",
                                "logits": [lg[k] for k in levels],
                                "label_index": 3 if lab else 0})
        if (i + 1) % 10 == 0 or (i + 1) == len(rows):
            print(f"  {i + 1}/{len(rows)} ({errors} errors, "
                  f"train={len(out['train'])} holdout={len(out['holdout'])})", flush=True)

    RESULTS.mkdir(parents=True, exist_ok=True)
    for name, key in (("train", "train"), ("holdout", "holdout")):
        p = RESULTS / f"rizzo_logits_{name}.jsonl"
        with p.open("w", encoding="utf-8") as fh:
            for r in out[key]:
                fh.write(json.dumps(r) + "\n")
        print(f"wrote {len(out[key])} rows -> {p.relative_to(REPO)}")
    if errors:
        raise SystemExit(f"{errors} rows failed")


if __name__ == "__main__":
    main()
