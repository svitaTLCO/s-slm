"""Post hoc same-candidate Jev stability probe; no generated source in stdout."""

import hashlib
import json
from pathlib import Path

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract


HERE = Path(__file__).resolve().parent
ARTIFACTS = Path("/app/data/swarm-deep-comparison-v1")


def main() -> None:
    manifest = json.loads((HERE / "manifest.json").read_text())
    cases = [
        ("broad_focused_rep0", manifest["track"]["broad"],
         ARTIFACTS / "rep0/broad_focused/track_math.txt"),
        ("split_focused_nearest_rep1", manifest["track"]["split"][1],
         ARTIFACTS / "rep1/split_focused/nearest.txt"),
    ]
    evaluator = JevEvaluator()
    for label, data, path in cases:
        candidate = path.read_text()
        contract = TaskContract.from_dict(data)
        digest = hashlib.sha256(candidate.encode()).hexdigest()
        for repetition in range(3):
            gate = evaluator.evaluate(contract, candidate)
            print(json.dumps({"case": label, "repetition": repetition,
                              "candidate_sha256": digest, "gate": gate.to_dict()}), flush=True)


if __name__ == "__main__":
    main()
