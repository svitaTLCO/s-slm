#!/usr/bin/env python3
"""
Convert the blind gate_dataset.jsonl into Laya's fine-tune row format.

Laya `finetune()` (laya.train) reads JSONL rows of
    {"state": <text>, "questions": {qid: question}, "expected": {qid: value}}
where `expected` is a boolean for noul and an int level index for score
(target_from_expected). `state` may be a plain string (serialize_state).

Mapping from our objective labels (never Jev-derived):
    reference_integrity  (noul)  -> bool, omitted when the label is None (non-python row)
    spec_compliance      (noul)  -> bool
    no_scope_creep       (noul)  -> bool
    code_quality         (score) -> 3 if quality_proxy else 0
        quality_proxy is the conjunction "all objective gates pass"; level 3
        ("Production-grade excellence") vs level 0 ("Broken / fragile") is the
        target that the production score gate (threshold >= 1.0) discriminates.

The `questions` dict keeps all four gate questions byte-identical to
gate_dataset.jsonl, so training renders exactly what the Jev wire sends.

Pure standard library. Safe under `python:3.13-alpine` in Docker.
"""

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "benchmarks" / "judge_bench" / "gate_dataset.jsonl"
OUT = REPO / "benchmarks" / "judge_bench" / "laya_finetune.jsonl"
TRAIN_OUT = REPO / "benchmarks" / "judge_bench" / "laya_finetune.train.jsonl"
EVAL_OUT = REPO / "benchmarks" / "judge_bench" / "laya_finetune.eval.jsonl"


def quality_level(proxy: bool) -> int:
    return 3 if proxy else 0


def main():
    rows = [json.loads(l) for l in SRC.read_text(encoding="utf-8").splitlines() if l.strip()]
    out_rows = []
    for row in rows:
        questions = row["questions"]
        labels = row["labels"]
        expected = {}
        if labels.get("spec_compliance") is not None:
            expected["spec_compliance"] = bool(labels["spec_compliance"])
        if labels.get("no_scope_creep") is not None:
            expected["no_scope_creep"] = bool(labels["no_scope_creep"])
        if labels.get("reference_integrity") is not None:
            expected["reference_integrity"] = bool(labels["reference_integrity"])
        if labels.get("quality_proxy") is not None:
            expected["code_quality"] = quality_level(labels["quality_proxy"])
        if not expected:
            continue  # nothing objective to learn on this row
        out_rows.append({"state": row["state"], "questions": questions,
                         "expected": expected})

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for r in out_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Deterministic 30% holdout (seeded), stratified by spec_compliance, so the
    # held-out rows judge generalisation instead of memorisation. The full file
    # above is kept for reference; training uses the two split files.
    #
    # CAVEAT (audited 2026-12-15): the 54 gate rows collapse to 32 unique
    # inputs -- several tasks produced byte-identical code across seeds, so a
    # state appears in BOTH split files. This means eval_rows is NOT a
    # memorisation-free holdout for the model trained here (10 of the 18 eval
    # rows share a state with the train split). The authoritative generalisation
    # check for Laya is the STATE-AWARE holdout in calibrate_thresholds.py
    # (--trained-on laya_finetune.train.jsonl), which keeps only rows whose
    # input never appears in the train split (8 rows). The seeded split below is
    # still used to build the eval file consumed by laya-train at train time
    # (it does not affect the learned weights), but any P3 calibration of the
    # fine-tuned model must use the state-aware holdout, not this one.
    import random
    rng = random.Random(20261215)
    pos = [r for r in out_rows if r["expected"].get("spec_compliance") is True]
    neg = [r for r in out_rows if r["expected"].get("spec_compliance") is False]
    rng.shuffle(pos)
    rng.shuffle(neg)
    n_eval = max(1, int(round(len(pos) * 0.30)))
    eval_rows = set(id(r) for r in pos[:n_eval]) | set(id(r) for r in neg[:n_eval])
    with TRAIN_OUT.open("w", encoding="utf-8") as fh:
        for r in out_rows:
            if id(r) not in eval_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with EVAL_OUT.open("w", encoding="utf-8") as fh:
        for r in out_rows:
            if id(r) in eval_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # summary
    n = len(out_rows)
    n_train = n - len(eval_rows)
    def frac(qid):
        vals = [r["expected"][qid] for r in out_rows if qid in r["expected"]]
        trues = sum(1 for v in vals if v)
        return trues, len(vals)
    spec = frac("spec_compliance")
    scope = frac("no_scope_creep")
    ref = frac("reference_integrity")
    qual = [r["expected"]["code_quality"] for r in out_rows if "code_quality" in r["expected"]]
    print(f"wrote {n} rows -> {OUT.relative_to(REPO)}")
    print(f"  train {n_train} rows -> {TRAIN_OUT.relative_to(REPO)}")
    print(f"  eval  {len(eval_rows)} rows -> {EVAL_OUT.relative_to(REPO)} (30% holdout, stratified)")
    print(f"  spec_compliance     {spec[0]}/{spec[1]} positive")
    print(f"  no_scope_creep      {scope[0]}/{scope[1]} positive")
    print(f"  reference_integrity {ref[0]}/{ref[1]} positive")
    print(f"  code_quality        {sum(1 for v in qual if v == 3)}/{len(qual)} level-3")


if __name__ == "__main__":
    main()
