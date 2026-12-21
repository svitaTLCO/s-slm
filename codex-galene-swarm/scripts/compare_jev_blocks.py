"""Exploratory paired Jev probe for the two-function track-math pilot candidate.

Run in Docker with the pilot ledger mounted read-only. The candidate never
leaves the process except in the Jev request and is never printed or saved.
"""

import json
import re
import sqlite3
import sys

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract


RUN_ID = "0a2b2202b2094b4a810179f4772ad8bf"
TASK_ID = "track-math"
LEDGER = "/ledger/swarm.sqlite3"


def load_pilot_candidate():
    db = sqlite3.connect(f"file:{LEDGER}?mode=ro&immutable=1", uri=True)
    try:
        row = db.execute(
            "SELECT contract_json, result_json FROM tasks WHERE run_id = ? AND task_id = ?",
            (RUN_ID, TASK_ID),
        ).fetchone()
    finally:
        db.close()
    if row is None or not row[1]:
        raise ValueError("Pilot task or result is missing")
    result = json.loads(row[1])
    candidate = result.get("candidate")
    if not isinstance(candidate, str) or not candidate.strip():
        raise ValueError("Pilot candidate is empty")
    return TaskContract.from_dict(json.loads(row[0])), candidate


def split_candidate(candidate):
    lines = candidate.strip().splitlines()
    if lines[0].startswith("```") and lines[-1].strip() == "```":
        lines = lines[1:-1]
    source = "\n".join(lines).strip()
    matches = list(re.finditer(r"^export function (\w+)\(", source, re.MULTILINE))
    names = [match.group(1) for match in matches]
    if names != ["makeTrackSamples", "nearestTrackPoint"]:
        raise ValueError(f"Unexpected exported functions: {names}")
    first = source[matches[0].start() : matches[1].start()].strip()
    second = source[matches[1].start() :].strip()
    if first + "\n\n" + second != source:
        raise ValueError("Split did not preserve the source exactly")
    return source, first, second


def scoped_contracts(original):
    base = original.to_dict()
    base["task_id"] = "track-samples-block"
    base["objective"] = "Implement only makeTrackSamples for the track-math module."
    base["interfaces"] = [original.interfaces[0], original.interfaces[2]]
    base["acceptance_checks"] = [original.acceptance_checks[0], original.acceptance_checks[2]]
    samples = TaskContract.from_dict(base)

    base["task_id"] = "nearest-point-block"
    base["objective"] = "Implement only nearestTrackPoint for the track-math module."
    base["interfaces"] = [original.interfaces[1], original.interfaces[2]]
    base["acceptance_checks"] = [original.acceptance_checks[1], original.acceptance_checks[2]]
    nearest = TaskContract.from_dict(base)
    return samples, nearest


def report(label, contract, candidate, evaluator):
    result = evaluator.evaluate(contract, candidate)
    print(json.dumps({
        "variant": label,
        "characters": len(candidate),
        "status": result.status,
        "reference_integrity": result.reference_integrity,
        "spec_compliance": result.spec_compliance,
        "no_scope_creep": result.no_scope_creep,
        "quality_score": result.quality_score,
        "latency_ms": result.latency_ms,
    }), flush=True)
    return result


def main():
    if sys.argv[1:] != ["--live"]:
        raise SystemExit("Pass --live to make three external Jev requests")
    original, raw = load_pilot_candidate()
    source, first, second = split_candidate(raw)
    samples, nearest = scoped_contracts(original)
    evaluator = JevEvaluator()
    whole = report("whole-stripped", original, source, evaluator)
    left = report("samples-block", samples, first, evaluator)
    right = report("nearest-block", nearest, second, evaluator)
    print(json.dumps({
        "variant": "aggregate-blocks",
        "status": "passed" if left.status == right.status == "passed" else "rejected",
        "whole_status": whole.status,
    }))


if __name__ == "__main__":
    main()
