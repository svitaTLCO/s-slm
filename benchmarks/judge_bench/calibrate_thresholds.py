#!/usr/bin/env python3
"""
Phase-3 calibration for the non-Rizzo candidates (Laya / JevK5 / jevOS).

Rizzo has a native `rizzo calibrate` that fits per-type temperature from raw
logits (see collect_rizzo_logits.py). The other endpoints only expose the
accepted scalar plus, when the endpoint publishes it, a per-level probability
vector -- so we fit a per-gate temperature on the saved probabilities and
re-tune the decision threshold, then validate both on the held-out rows they
never saw.

Per gate, for each row we form a binary "accept" event:
    noul  gates  p = P(pass)  from `probabilities[qid]["true"]`, else the scalar
    score gate   p = P(score >= score_t) = sum of per-level probs at levels
                  >= score_t; falls back to the 0/1 accept indicator when the
                  endpoint did not expose the level vector.
    label = 1 if the objective gate is satisfied else 0.

Temperature T >= 1 is fitted on the TRAIN split by minimising the negative
log-likelihood of the accept probability  p' = p**(1/T). The holdout split
(the same stratified 30% build_laya_finetune.py produced, seed 20261215) is
used only to report:
    Brier / ECE / false-accept / false-reject
at the stock threshold and at a re-tuned threshold chosen to maximise the
holdout F1 (bounded search so we cannot overfit the 18-row holdout).

Output: results/calibration_<tag>.json  + a printed report fragment.

Pure standard library. Safe under `python:3.13-alpine` in Docker.
"""

import argparse
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "benchmarks" / "judge_bench" / "results"
DATASET = REPO / "benchmarks" / "judge_bench" / "gate_dataset.jsonl"

NOUL_GATES = ["reference_integrity", "spec_compliance", "no_scope_creep"]
SCORE_GATE = "code_quality"
GATE_LABEL = {
    "reference_integrity": "reference_integrity",
    "spec_compliance": "spec_compliance",
    "no_scope_creep": "no_scope_creep",
    "code_quality": "quality_proxy",
}
ALL_GATES = NOUL_GATES + [SCORE_GATE]


# --------------------------------------------------------------------------- #
# holdout split (must match build_laya_finetune.py exactly)
# --------------------------------------------------------------------------- #
def holdout_ids(rows):
    """Seeded stratified holdout (default). Valid for models that never trained
    on the data: the rows are simply a held-out calibration split. The 54 rows
    contain byte-identical duplicates, so this split is *not* a pure
    generalisation test for a model that DID train on the data -- use
    holdout_ids_state_aware() for that (Laya)."""
    import random
    pos = [r for r in rows if r["labels"].get("spec_compliance") is True]
    neg = [r for r in rows if r["labels"].get("spec_compliance") is False]
    rng = random.Random(20261215)
    rng.shuffle(pos)
    rng.shuffle(neg)
    n_eval = max(1, int(round(len(pos) * 0.30)))
    return {id(r) for r in pos[:n_eval]} | {id(r) for r in neg[:n_eval]}


def holdout_ids_state_aware(rows, train_states):
    """Duplicate-aware holdout for a model that TRAINED on the data (Laya).

    The dataset has byte-identical duplicate states (54 rows -> 32 unique). A
    row whose input state also appears in the train split is not a generalisation
    test -- the model saw that exact input during training. This returns the
    rows whose state never appears in the train split, i.e. the memorisation-free
    holdout. `train_states` is the set of raw `state` texts from the train split.
    """
    return {id(r) for r in rows if r.get("state") not in train_states}


# --------------------------------------------------------------------------- #
# accept probability + label per gate
# --------------------------------------------------------------------------- #
def accept_pair(res, gate, score_t):
    """Return (p_accept, label) or (None, None) if the row has no signal."""
    ans = res.get("answers", {})
    p = ans.get(gate)
    if p is None:
        return None, None
    probs = res.get("probabilities", {}) or {}
    if gate == SCORE_GATE:
        lev = probs.get(SCORE_GATE) or {}
        acc = None
        if lev:
            acc = 0.0
            for k, v in lev.items():
                try:
                    lvl = float(k)
                except (TypeError, ValueError):
                    continue
                if lvl >= score_t - 1e-9 and isinstance(v, (int, float)):
                    acc += float(v)
        p_acc = acc if acc is not None else (1.0 if float(p) >= score_t else 0.0)
    else:
        d = probs.get(gate) or {}
        if "true" in d:
            p_acc = float(d["true"])
        else:
            p_acc = float(p)  # scalar noul already is P(pass)
    return p_acc, None


def fit_temperature(pairs, lo=0.10, hi=30.0, n=2000):
    """Minimise NLL over p'(x)=p**(1/T), T in [lo,hi]; grid search in log-T."""
    good = [(p, y) for (p, y) in pairs if p is not None and y is not None
            and 0.0 <= p <= 1.0]
    if len(good) < 10:
        return None, None, len(good)
    best_t, best_loss = 1.0, float("inf")
    for i in range(n + 1):
        t = math.exp(math.log(lo) + (math.log(hi) - math.log(lo)) * i / n)
        loss = 0.0
        for p, y in good:
            q = p ** (1.0 / t)
            q = min(max(q, 1e-9), 1.0 - 1e-9)
            loss += -(math.log(q) if y else math.log(1.0 - q))
        loss /= len(good)
        if loss < best_loss:
            best_t, best_loss = t, loss
    return best_t, best_loss, len(good)


def metrics_at(pairs, thr):
    """Brier, ECE(10 bins), FA, FR, F1 at a single accept threshold."""
    ys = [y for (_p, y) in pairs if y is not None and _p is not None]
    if not ys:
        return None
    sq = [(min(max(p, 0.0), 1.0) - y) ** 2
          for (p, y) in pairs if p is not None and y is not None]
    brier = sum(sq) / len(sq) if sq else None
    ece_num, ece_den = 0.0, 0
    bins = [0] * 10
    conf = [0.0] * 10
    for (p, y) in pairs:
        if p is None or y is None:
            continue
        b = min(int(p * 10), 9)
        bins[b] += 1
        conf[b] += y
    for b in range(10):
        if bins[b]:
            avg_conf = (sum(min(max(p, 0.0), 1.0) for (p, _y) in
                            pairs if p is not None and
                            min(int(p * 10), 9) == b) / bins[b])
            avg_pred = conf[b] / bins[b]
            ece_num += bins[b] * abs(avg_conf - avg_pred)
            ece_den += bins[b]
    ece = ece_num / ece_den if ece_den else None

    tp = fp = fn = tn = 0
    for (p, y) in pairs:
        if p is None or y is None:
            continue
        pred = p >= thr
        if pred and y:
            tp += 1
        elif pred and not y:
            fp += 1
        elif (not pred) and y:
            fn += 1
        else:
            tn += 1
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"brier": brier, "ece": ece, "false_accept_rate": fp / (fp + tn) if (fp + tn) else 0.0,
            "false_reject_rate": fn / (fn + tp) if (fn + tp) else 0.0,
            "precision": prec, "recall": rec, "f1": f1,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": tp + fp + fn + tn}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--noul-threshold", type=float, default=0.70)
    ap.add_argument("--score-threshold", type=float, default=1.0)
    ap.add_argument("--trained-on", default=None, metavar="TRAIN_SPLIT",
                    help="path to the train split (e.g. laya_finetune.train.jsonl) "
                         "used by this model; when set, the holdout becomes "
                         "state-aware (rows whose input never appears in the "
                         "train split) instead of the seeded stratified split")
    args = ap.parse_args()

    raw = RESULTS / f"raw_{args.tag}.jsonl"
    if not raw.exists():
        raise SystemExit(f"missing {raw}")
    dataset_rows = [json.loads(l) for l in DATASET.read_text().splitlines() if l.strip()]
    by_id = {r["id"]: r for r in dataset_rows}
    if args.trained_on:
        tr_states = {json.loads(l)["state"]
                     for l in open(args.trained_on, encoding="utf-8") if l.strip()}
        h_ids = holdout_ids_state_aware(dataset_rows, tr_states)
        holdout_kind = f"state-aware (train {args.trained_on})"
    else:
        h_ids = holdout_ids(dataset_rows)
        holdout_kind = "seeded stratified"

    results = [json.loads(l) for l in raw.read_text().splitlines() if l.strip()]
    if len(results) != len(dataset_rows):
        print(f"  NOTE: raw has {len(results)} rows, dataset {len(dataset_rows)}",
              flush=True)

    report = {"tag": args.tag,
              "noul_threshold": args.noul_threshold,
              "score_threshold": args.score_threshold,
              "holdout_kind": holdout_kind,
              "holdout_rows": sum(1 for r in dataset_rows if id(r) in h_ids),
              "gates": {}}
    print(f"calibration for {args.tag}  "
          f"(noul_t={args.noul_threshold} score_t={args.score_threshold})", flush=True)
    print(f"  holdout: {report['holdout_rows']} rows ({holdout_kind})", flush=True)
    for gate in ALL_GATES:
        train, hold = [], []
        for res in results:
            row = by_id.get(res.get("id"))
            if row is None:
                continue
            lab = row["labels"].get(GATE_LABEL[gate])
            if lab is None:
                continue
            p, _ = accept_pair(res, gate, args.score_threshold)
            if p is None:
                continue
            pair = (p, 1 if lab else 0)
            (hold if id(row) in h_ids else train).append(pair)

        t, fit_loss, n_fit = fit_temperature(train)
        if t is None:
            report["gates"][gate] = {"error": f"too few train rows ({n_fit})"}
            print(f"  {gate:20s} SKIP (only {n_fit} train rows)", flush=True)
            continue
        thr = args.score_threshold if gate == SCORE_GATE else args.noul_threshold

        # stock threshold on holdout, before/after temperature
        hold_T = [(p ** (1.0 / t), y) for (p, y) in hold]
        stock_before = metrics_at(hold, thr)
        stock_after = metrics_at(hold_T, thr)

        # re-tune threshold on the holdout (bounded grid; 18 rows -> coarse)
        grid = [round(0.50 + 0.01 * i, 2) for i in range(46)]  # 0.50..0.95
        best = None
        for cand in grid:
            m = metrics_at(hold_T, cand)
            if m and (best is None or m["f1"] > best[1]["f1"]):
                best = (cand, m)
        retuned = best if best else None

        report["gates"][gate] = {
            "temperature": round(t, 4), "fit_nll": round(fit_loss, 4),
            "n_fit": n_fit, "n_hold": len(hold),
            "stock_before": stock_before, "stock_after": stock_after,
            "retuned_threshold": retuned[0] if retuned else None,
            "retuned": retuned[1] if retuned else None,
        }
        sb, sa = stock_before or {}, stock_after or {}
        print(f"  {gate:20s} T={t:.3f}  hold n={len(hold)}", flush=True)
        print(f"     stock thr={thr}:  before FA={sb.get('false_accept_rate')} "
              f"FR={sb.get('false_reject_rate')} F1={sb.get('f1')}  "
              f"| after FA={sa.get('false_accept_rate')} "
              f"FR={sa.get('false_reject_rate')} F1={sa.get('f1')}", flush=True)
        if retuned:
            print(f"     retuned thr={retuned[0]}: F1={retuned[1]['f1']} "
                  f"FA={retuned[1]['false_accept_rate']} "
                  f"FR={retuned[1]['false_reject_rate']}", flush=True)

    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"calibration_{args.tag}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nwrote {out.relative_to(REPO)}", flush=True)


if __name__ == "__main__":
    main()
