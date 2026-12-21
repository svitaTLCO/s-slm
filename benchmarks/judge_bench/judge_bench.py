#!/usr/bin/env python3
"""
Reusable Jev-gate benchmark harness.

For every row in the blind gate dataset it sends the EXACT Tier-2 payload that
scripts/jev_swarm.py sends to Jev ({state, model, questions}) to a configurable
`POST /v1/systemone` endpoint, parses the `noul` / `score` answers, and reports:

  per gate (binary, threshold-gated):
      n, accept_rate, accuracy, false_accept_rate, false_reject_rate,
      precision, recall, f1, and (noul only) Brier + ECE
  overall:
      gate agreement (classifier overall pass vs objective `passed`),
      overall false-accept / false-reject, request latency p50/p95/mean

The raw per-row answers are saved so Phase 3 (calibration) can re-use them
without re-running the model.

Pure standard library. Runs under `python:3.13-alpine` in Docker.

Usage:
  python judge_bench.py --endpoint http://127.0.0.1:8017/v1/systemone \
      --model-name jev-latest [--api-key KEY] [--limit N] [--tag NAME]

  python judge_bench.py --self-test      # no network: unit-test the metrics
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DEFAULT_DATASET = REPO / "benchmarks" / "judge_bench" / "gate_dataset.jsonl"
OUT_DIR = REPO / "benchmarks" / "judge_bench" / "results"

NOUL_GATE_IDS = ["reference_integrity", "spec_compliance", "no_scope_creep"]
SCORE_GATE_IDS = ["code_quality"]
ALL_GATES = NOUL_GATE_IDS + SCORE_GATE_IDS
# gate id -> dataset label key (the score gate is labelled by the objective proxy)
GATE_LABEL = {
    "reference_integrity": "reference_integrity",
    "spec_compliance": "spec_compliance",
    "no_scope_creep": "no_scope_creep",
    "code_quality": "quality_proxy",
}
OVERALL_LABEL = "quality_proxy"  # equals the objective `passed` (vis & hidden & constraints)

DEFAULT_NOUL_T = 0.70
DEFAULT_SCORE_T = 1.0


# --------------------------------------------------------------------------- #
# metrics (pure functions, unit-testable without network)
# --------------------------------------------------------------------------- #
def binary_metrics(probs, labels, threshold):
    """probs: list of float (predicted P(accept)); labels: list of 0/1."""
    n = len(labels)
    if n == 0:
        return {"n": 0}
    tp = fp = fn = tn = 0
    for p, y in zip(probs, labels):
        accept = p >= threshold
        if accept and y == 1:
            tp += 1
        elif accept and y == 0:
            fp += 1
        elif (not accept) and y == 1:
            fn += 1
        else:
            tn += 1
    acc = (tp + tn) / n
    far = fp / (fp + tn) if (fp + tn) else 0.0  # false accept rate
    frr = fn / (fn + tp) if (fn + tp) else 0.0  # false reject rate
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tn_tp := (tp + fn)) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "n": n,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accept_rate": (tp + fp) / n,
        "accuracy": acc,
        "false_accept_rate": far,
        "false_reject_rate": frr,
        "precision": prec,
        "recall": rec,
        "f1": f1,
    }


def brier_score(probs, labels):
    if not labels:
        return None
    return sum((p - y) ** 2 for p, y in zip(probs, labels)) / len(labels)


def ece(probs, labels, bins=10):
    if not labels:
        return None
    total = len(labels)
    err = 0.0
    for b in range(bins):
        lo = b / bins
        hi = (b + 1) / bins
        idx = [i for i, p in enumerate(probs) if (lo <= p < hi) or (b == bins - 1 and p == hi)]
        if not idx:
            continue
        conf = sum(probs[i] for i in idx) / len(idx)
        acc = sum(labels[i] for i in idx) / len(idx)
        err += (len(idx) / total) * abs(conf - acc)
    return err


def percentile(vals, pct):
    if not vals:
        return None
    s = sorted(vals)
    k = (len(s) - 1) * (pct / 100)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


def _overall_pass(vals, noul_t, score_t):
    """Classifier overall pass: every usable gate must clear its threshold."""
    for gate, v in zip(ALL_GATES, vals):
        if v is None:
            continue
        if gate in SCORE_GATE_IDS:
            if v < score_t:
                return False
        elif v < noul_t:
            return False
    return True


# --------------------------------------------------------------------------- #
# request / parse
# --------------------------------------------------------------------------- #
def http_post(url, payload, api_key=None, timeout=90):
    headers = {"Content-Type": "application/json", "User-Agent": "judge-bench/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers=headers, method="POST")
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data, (time.perf_counter() - t0)


def evaluate_one(endpoint, row, model_name, api_key=None, timeout=90, extra_body=None):
    payload = {"state": row["state"], "model": model_name, "questions": row["questions"]}
    if extra_body:
        payload.update(extra_body)
    data, elapsed = http_post(endpoint, payload, api_key, timeout)
    answers = data.get("answers")
    out = {"id": row["id"], "elapsed_ms": elapsed * 1000.0,
           "answers": {}, "probabilities": {}}
    if not isinstance(answers, dict):
        raise RuntimeError(f"{row['id']}: response missing answers object")
    for qid in row["questions"]:
        a = answers.get(qid)
        if not isinstance(a, dict):
            out["answers"][qid] = None
            continue
        t = a.get("type")
        if t == "noul":
            p = float(a.get("noul", 0.0))
            out["answers"][qid] = p
            out["probabilities"][qid] = {"true": p, "false": 1.0 - p}
        elif t == "score":
            out["answers"][qid] = float(a.get("score", 0.0))
            # per-level probability vector (keys are level index strings)
            out["probabilities"][qid] = a.get("probabilities") or {}
        elif t == "choice":
            out["answers"][qid] = {"choice": a.get("choice"),
                                   "probabilities": a.get("probabilities")}
            out["probabilities"][qid] = a.get("probabilities") or {}
        else:
            out["answers"][qid] = None
    return out


# --------------------------------------------------------------------------- #
# aggregation
# --------------------------------------------------------------------------- #
def aggregate(results, dataset, noul_t, score_t):
    by_gate = {}
    for gate in ALL_GATES:
        probs, labels = [], []
        for res, row in zip(results, dataset):
            p = res["answers"].get(gate)
            lab = row["labels"].get(GATE_LABEL[gate])
            if p is None or lab is None:
                continue
            if gate in SCORE_GATE_IDS:
                # accept iff score >= score_t. If the endpoint exposed a
                # per-level probability vector, P(accept) = sum of the levels
                # the threshold would accept; otherwise fall back to the 0/1
                # accept indicator (degenerate point estimate).
                lev = res.get("probabilities", {}).get(gate) or {}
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
                probs.append(acc if acc is not None else (1.0 if p >= score_t else 0.0))
            else:
                probs.append(p)
            labels.append(1 if lab else 0)
        thr = score_t if gate in SCORE_GATE_IDS else noul_t
        m = binary_metrics(probs, labels, thr)
        m["brier"] = brier_score(probs, labels)
        m["ece"] = ece(probs, labels)
        by_gate[gate] = m

    # overall gate agreement: classifier overall pass vs objective `passed`
    overall_probs, overall_labels = [], []
    for res, row in zip(results, dataset):
        vals = [res["answers"].get(g) for g in ALL_GATES]
        if all(v is None for v in vals):
            continue
        overall_probs.append(1.0 if _overall_pass(vals, noul_t, score_t) else 0.0)
        overall_labels.append(1 if row["labels"].get(OVERALL_LABEL) else 0)
    overall = binary_metrics(overall_probs, overall_labels, 0.5)

    lat = [r["elapsed_ms"] for r in results if r.get("elapsed_ms") is not None]
    latency = {
        "n": len(lat),
        "mean_ms": sum(lat) / len(lat) if lat else None,
        "p50_ms": percentile(lat, 50),
        "p95_ms": percentile(lat, 95),
        "total_s": round(sum(lat) / 1000.0, 2),
    }
    return {"per_gate": by_gate, "overall": overall, "latency": latency}


# --------------------------------------------------------------------------- #
# self test
# --------------------------------------------------------------------------- #
def self_test():
    # a gate that is perfect
    probs = [0.9, 0.8, 0.1, 0.2]
    labels = [1, 1, 0, 0]
    m = binary_metrics(probs, labels, 0.7)
    assert m["n"] == 4 and m["accuracy"] == 1.0 and m["false_accept_rate"] == 0.0, m
    assert m["false_reject_rate"] == 0.0 and m["precision"] == 1.0 and m["recall"] == 1.0, m

    # a gate that always accepts
    m2 = binary_metrics([0.99, 0.99, 0.99, 0.99], [1, 0, 1, 0], 0.7)
    assert m2["false_accept_rate"] == 1.0, m2          # 2 bad accepted of 2 bad
    assert m2["false_reject_rate"] == 0.0, m2
    assert abs(m2["precision"] - 0.5) < 1e-9, m2

    # Brier
    assert abs(brier_score([0.9, 0.1], [1, 0]) - 0.01) < 1e-9
    assert brier_score([0.5, 0.5], [1, 0]) == 0.25
    # ECE of a perfectly calibrated set
    e = ece([0.9, 0.9, 0.1, 0.1], [1, 1, 0, 0], bins=10)
    assert e is not None and e < 0.2, e
    # percentile
    assert percentile([1, 2, 3, 4], 50) == 2.5
    print("self-test OK: binary_metrics, brier, ece, percentile all pass")


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Jev gate benchmark harness")
    ap.add_argument("--endpoint", default=None, help="POST /v1/systemone URL")
    ap.add_argument("--model-name", default="jev-latest", help="value for request 'model'")
    ap.add_argument("--api-key", default=None, help="Bearer key (optional)")
    ap.add_argument("--dataset", default=str(DEFAULT_DATASET))
    ap.add_argument("--limit", type=int, default=0, help="max rows (0 = all)")
    ap.add_argument("--noul-threshold", type=float, default=DEFAULT_NOUL_T)
    ap.add_argument("--score-threshold", type=float, default=DEFAULT_SCORE_T)
    ap.add_argument("--tag", default="run", help="result tag")
    ap.add_argument("--timeout", type=float, default=90.0)
    ap.add_argument("--warmup", type=int, default=2,
                    help="unmeasured replays of the first row before timing (0 to disable)")
    ap.add_argument("--extra-body", default=None,
                    help='extra top-level JSON fields merged into the request body '
                         '(e.g. \'{"max_len": 2048, "head_max_len": 384}\')')
    ap.add_argument("--resume", action="store_true",
                    help="reuse the successful rows of a prior run with the same tag "
                         "and only re-run the rest (after an interrupted batch)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    extra_body = None
    if args.extra_body:
        extra_body = json.loads(args.extra_body)

    if args.self_test:
        self_test()
        return

    if not args.endpoint:
        ap.error("--endpoint is required (or use --self-test)")

    dataset = [json.loads(l) for l in Path(args.dataset).read_text().splitlines() if l.strip()]
    if args.limit:
        dataset = dataset[: args.limit]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = OUT_DIR / f"raw_{args.tag}.jsonl"

    # resume: reuse the successful rows of a prior (possibly interrupted) run,
    # so a killed batch does not burn another full pass over the model
    done = {}
    if args.resume and raw_path.exists():
        for line in raw_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("elapsed_ms") is not None:
                done[r["id"]] = r
        print(f"  resuming: {len(done)} rows already scored, "
              f"{len(dataset) - len(done)} to run", file=sys.stderr)

    results = []
    errors = 0
    if args.warmup and dataset:
        try:
            for _ in range(args.warmup):
                evaluate_one(args.endpoint, dataset[0], args.model_name, args.api_key, args.timeout, extra_body)
            print(f"  warmed up {args.warmup}x (first row, unmeasured)", file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            print(f"  warmup failed (continuing): {exc}", file=sys.stderr)
    # incremental raw writes: one flushed line per row, so an interrupted run
    # keeps everything it already scored
    with raw_path.open("a" if args.resume else "w", encoding="utf-8") as fh:
        for i, row in enumerate(dataset):
            if row["id"] in done:
                results.append(done[row["id"]])
                continue
            try:
                res = evaluate_one(args.endpoint, row, args.model_name, args.api_key, args.timeout, extra_body)
            except Exception as exc:  # noqa: BLE001
                errors += 1
                print(f"  ERR {row['id']}: {exc}", file=sys.stderr)
                res = {"id": row["id"], "elapsed_ms": None,
                       "answers": {g: None for g in ALL_GATES}, "probabilities": {}}
            results.append(res)
            fh.write(json.dumps(res, ensure_ascii=False) + "\n")
            fh.flush()
            if (i + 1) % 10 == 0 or (i + 1) == len(dataset):
                print(f"  {i + 1}/{len(dataset)} done ({errors} errors)", file=sys.stderr)

    agg = aggregate(results, dataset, args.noul_threshold, args.score_threshold)

    agg_path = OUT_DIR / f"agg_{args.tag}.json"
    agg_path.write_text(json.dumps({
        "tag": args.tag, "endpoint": args.endpoint, "model_name": args.model_name,
        "dataset": args.dataset, "n_rows": len(dataset), "errors": errors,
        "noul_threshold": args.noul_threshold, "score_threshold": args.score_threshold,
        "extra_body": extra_body,
        "aggregates": agg,
    }, indent=2, ensure_ascii=False))

    # pretty table
    print(f"\n=== Jev gate bench: {args.tag} (n={len(dataset)}, {errors} errors) ===")
    print(f"endpoint: {args.endpoint}")
    for gate in ALL_GATES:
        m = agg["per_gate"][gate]
        if m.get("n", 0) == 0:
            print(f"  {gate:22s} n=0 (no usable answers)")
            continue
        extra = ""
        if "brier" in m:
            extra = f" | Brier={m['brier']:.3f} ECE={m['ece']:.3f}"
        print(f"  {gate:22s} n={m['n']:3d} acc={m['accuracy']:.3f} "
              f"falseAcc={m['false_accept_rate']:.3f} falseRej={m['false_reject_rate']:.3f} "
              f"F1={m['f1']:.3f}{extra}")
    o = agg["overall"]
    print(f"  {'OVERALL gate match':22s} n={o.get('n',0):3d} acc={o.get('accuracy',0):.3f} "
          f"falseAcc={o.get('false_accept_rate',0):.3f} falseRej={o.get('false_reject_rate',0):.3f}")
    lt = agg["latency"]
    if lt["n"]:
        print(f"  latency: n={lt['n']} mean={lt['mean_ms']:.0f}ms p50={lt['p50_ms']:.0f}ms "
              f"p95={lt['p95_ms']:.0f}ms total={lt['total_s']}s")
    else:
        print("  latency: n=0 (all requests failed)")
    print(f"\nraw -> {raw_path.relative_to(REPO)}")
    print(f"agg -> {agg_path.relative_to(REPO)}")


if __name__ == "__main__":
    main()
