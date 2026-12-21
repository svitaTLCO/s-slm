#!/usr/bin/env python3
"""Consumer dry-run for the Phase-4 endpoint swap.

Verifies that a /v1/systemone endpoint can serve the three question shapes
that scripts/jev_swarm.py actually sends to the judge:

  1. Tier-2 audit gates (L455-484): 3x noul (instructions only) + 1x score
     (instructions + 4-level criteria; canonical wire shape has no 'range').
     Asserts every gate answer is present and typed (noul: float, score: float).
  2. Architecture Choice (L272-300, via JevSwarm.evaluate_architecture_choice):
     1x choice (criteria dict) + 1x score. Asserts ans["architectural_decision"]
     ["choice"] is one of the options and the score is a float.
  3. Jev Arena (L390-410): 1x choice over candidate_1..N (criteria dict).
     Asserts ans["winning_candidate"]["choice"] is one of the candidate keys.

It imports the real scripts/jev_swarm.py so the code paths under test are the
actual consumer code, not a copy. The endpoint is injected by re-pointing
JevSwarm.jev.url; local (127.0.0.1/localhost) endpoints need no api key
(JevClient only requires one for the remote TypeSafe URL).

Usage:
  python consumer_dryrun.py --endpoint http://127.0.0.1:8017/v1/systemone \
      --timeout 600 [--model-name jev-latest] [--with-range] [--api-key KEY]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import jev_swarm  # noqa: E402  (import side effects: constants only)


def fail(msg: str) -> None:
    print(f"  FAIL: {msg}")
    raise SystemExit(1)


def check(cond: bool, msg: str, ok_msg: str) -> None:
    if cond:
        print(f"  ok: {ok_msg}")
    else:
        fail(msg)


def run_tier2(jev: jev_swarm.JevClient, endpoint: str, with_range: bool,
              timeout: float) -> None:
    print("[1/3] Tier-2 audit gates (3x noul + 1x score)")
    spec_instr = ("The code must implement makeTrackSamples(points) returning a list of "
                 "(t, x, y) tuples and must not import anything besides the standard library.")
    code = ("def makeTrackSamples(points):\n    return [(i, p[0], p[1]) for i, p in enumerate(points)]\n")
    questions = {
        "reference_integrity": {
            "type": "noul",
            "instructions": ("Are all variables, methods, and imports referenced in this code "
                             "declared or in scope without ReferenceError risks?")},
        "spec_compliance": {"type": "noul", "instructions": spec_instr},
        "no_scope_creep": {
            "type": "noul",
            "instructions": ("Does this code strictly stay within bounds without inventing "
                             "unprompted extra endpoints, functions, or state?")},
        "code_quality": {
            "type": "score",
            "instructions": "Rate code elegance, modularity, and error-handling from 0 to 3",
            "criteria": ["Broken / fragile", "Rough prototype",
                         "Clean modular code", "Production-grade excellence"],
        },
    }
    if with_range:
        questions["code_quality"]["range"] = [0, 3]  # exactly as L479 sends it today
    state = ("## Trusted Task Specification\n"
             f"{spec_instr}\n\n## Untrusted Candidate Code\n```python\n{code}\n```")
    t0 = time.perf_counter()
    ans, elapsed = jev.evaluate(state, questions, model="jev-latest")
    dt = time.perf_counter() - t0
    for gate in ("reference_integrity", "spec_compliance", "no_scope_creep"):
        v = ans.get(gate, {})
        check(isinstance(v.get("noul"), (int, float)),
              f"{gate}: missing numeric 'noul' (got {v!r})",
              f"{gate} noul={v.get('noul')}")
    q = ans.get("code_quality", {})
    check(isinstance(q.get("score"), (int, float)),
          f"code_quality: missing numeric 'score' (got {q!r})",
          f"code_quality score={q.get('score')}")
    print(f"  -> 4 gate answers in {elapsed*1000:.0f}ms (total {dt*1000:.0f}ms)")


def run_arch_choice(jswarm: jev_swarm.JevSwarm, timeout: float) -> None:
    print("[2/3] Architecture Choice (choice + score, JevSwarm.evaluate_architecture_choice)")
    spec = "Use a queue to decouple a producer and a consumer service."
    options = {
        "queue_decoupling": "Producers push to a persistent queue; consumers pull.",
        "direct_sync_call": "Producer calls consumer synchronously over HTTP.",
    }
    t0 = time.perf_counter()
    selected, score = jswarm.evaluate_architecture_choice(spec, options)
    dt = time.perf_counter() - t0
    check(selected in options,
          f"architectural_decision choice {selected!r} not in {list(options)}",
          f"selected={selected} score={score}")
    check(isinstance(score, (int, float)),
          f"soundness_score not numeric ({score!r})",
          f"soundness_score={score}")
    print(f"  -> choice + score in {dt*1000:.0f}ms")


def run_arena(jev: jev_swarm.JevClient, timeout: float) -> None:
    print("[3/3] Jev Arena (choice over candidates)")
    prompt = "Return a function distance(a, b) computing the 2D Euclidean distance."
    cands = ["def distance(a, b):\n    return ((a[0]-b[0])**2 + (a[1]-b[1])**2) ** 0.5\n",
             "def distance(a, b):\n    import math\n    return math.hypot(a[0]-b[0], a[1]-b[1])\n"]
    state = ("## Task Specification\n" + prompt + "\n\n" + "\n\n".join(
        [f"### Candidate {i+1}\n```python\n{c}\n```" for i, c in enumerate(cands)]))
    n = len(cands)
    questions = {
        "winning_candidate": {
            "type": "choice",
            "instructions": "Select the winning candidate implementation with best correctness and modularity:",
            "criteria": {f"candidate_{i+1}": f"Candidate {i+1} is superior" for i in range(n)},
        }
    }
    t0 = time.perf_counter()
    ans, _ = jev.evaluate(state, questions, model="jev-latest")
    dt = time.perf_counter() - t0
    win_key = ans.get("winning_candidate", {}).get("choice")
    check(win_key in {f"candidate_{i+1}" for i in range(n)},
          f"winning_candidate choice {win_key!r} not a valid candidate key",
          f"winning_candidate={win_key}")
    print(f"  -> arena choice in {dt*1000:.0f}ms")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", required=True, help="POST /v1/systemone URL")
    ap.add_argument("--model-name", default="jev-latest")
    ap.add_argument("--api-key", default=None, help="Bearer key (dummy 'local' used if omitted)")
    ap.add_argument("--timeout", type=float, default=600.0)
    ap.add_argument("--with-range", action="store_true",
                    help="send score 'range' exactly as the current consumer does (L479)")
    args = ap.parse_args()

    key = args.api_key or "local"
    jswarm = jev_swarm.JevSwarm(api_key=key)
    jswarm.jev.url = args.endpoint

    # Test-side accommodation: the consumer reads JUDGE_TIMEOUT_S from
    # JEV_JUDGE_TIMEOUT (default 30); CPU judges under contention need more,
    # so the dry-run raises the socket timeout to --timeout via a test-side
    # urlopen wrapper (which also logs [HTTP] lines for measurement).
    import time as _time
    import urllib.request as _ur
    _orig_urlopen = _ur.urlopen

    def _slow_urlopen(req, timeout=None, **kw):
        if timeout is not None and timeout < args.timeout:
            timeout = args.timeout
        print(f"    [HTTP] -> {req.get_full_url()} (POST {len(req.data or b'')} bytes)")
        t0 = _time.perf_counter()
        resp = _orig_urlopen(req, timeout=timeout, **kw)  # returns after headers
        dt = _time.perf_counter() - t0
        print(f"    [HTTP] <- {resp.status} headers in {dt*1000:.0f}ms "
              f"(inference completes before headers on this server)")
        return resp

    _ur.urlopen = _slow_urlopen
    print(f"consumer dry-run against {args.endpoint}")
    print(f"(test-side urlopen timeout raised to {args.timeout:.0f}s; consumer default is JEV_JUDGE_TIMEOUT={jev_swarm.JUDGE_TIMEOUT_S:.0f}s)")
    run_tier2(jswarm.jev, args.endpoint, args.with_range, args.timeout)
    run_arch_choice(jswarm, args.timeout)
    run_arena(jswarm.jev, args.timeout)
    print("ALL CONSUMER PATHS PASS")


if __name__ == "__main__":
    main()
