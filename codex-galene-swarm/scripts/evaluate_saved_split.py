"""Re-evaluate the saved fenced function after deterministic normalization."""

import hashlib
import json
from pathlib import Path

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract
from codex_galene_swarm.providers import normalize_candidate
from probe_split_track import TASKS


def main() -> None:
    data = next(item for item in TASKS if item["task_id"] == "nearest") | {"normalize_code_fences": True}
    contract = TaskContract.from_dict(data)
    raw = Path("/app/data/split-track-probe-20260928/nearest.txt").read_text()
    candidate, normalization = normalize_candidate(contract, raw)
    gate = JevEvaluator().evaluate(contract, candidate)
    print(json.dumps({"normalization": normalization,
                      "candidate_sha256": hashlib.sha256(candidate.encode()).hexdigest(),
                      "jev": gate.to_dict()}))


if __name__ == "__main__":
    main()
