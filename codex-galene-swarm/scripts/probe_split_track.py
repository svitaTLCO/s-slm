"""Exploratory two-task Galene/Jev probe; keeps candidates out of stdout."""

import hashlib
import json
from pathlib import Path

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract
from codex_galene_swarm.providers import GaleneProvider, ProviderError


OUT = Path("/tmp/split-track-probe")
GOAL = "Build an original, small JavaScript track mathematics module for an overhead racer."
TASKS = [
    {
        "task_id": "samples", "role": "implementer",
        "objective": "Implement only makeTrackSamples(count = 240) for src/track-math.js.",
        "interfaces": ["Export makeTrackSamples(count = 240), returning exactly count ordered finite {x,z} points on a closed, non-self-intersecting deformed oval. No imports."],
        "allowed_files": ["src/track-math.js"],
        "acceptance_checks": [
            "For count 240, return exactly 240 finite points; no repeated final point.",
            "The path is smooth, closed, and has no self intersection.",
            "Export only makeTrackSamples; valid raw JavaScript ES module source.",
        ],
        "context": "XZ is the horizontal plane. The next task will consume this ordered point array. Simple sinusoidal deformation of an oval is enough.",
        "output_kind": "code", "prompt_profile": "focused_v1", "jev_check_diagnostics": True,
        "max_tokens": 1600,
    },
    {
        "task_id": "nearest", "role": "implementer",
        "objective": "Implement only nearestTrackPoint(samples, x, z) for src/track-math.js.",
        "interfaces": ["Export nearestTrackPoint(samples, x, z), returning {x,z,tangentX,tangentZ,distance,progress,index}. samples is an ordered cyclic array of at least 3 finite {x,z} points. No imports."],
        "allowed_files": ["src/track-math.js"],
        "acceptance_checks": [
            "Project onto every segment including the closing segment, not only vertices.",
            "Return finite nearest position, nonnegative distance, unit forward tangent, progress in [0,1), and integer segment index.",
            "Export only nearestTrackPoint; valid raw JavaScript ES module source.",
        ],
        "context": "XZ is the horizontal plane. For each segment, clamp projection to [0,1]. Progress may be (segment index + projection)/samples.length.",
        "output_kind": "code", "prompt_profile": "focused_v1", "jev_check_diagnostics": True,
        "max_tokens": 1600,
    },
]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    provider = GaleneProvider()
    evaluator = JevEvaluator()
    rows = []
    code = []
    for data in TASKS:
        contract = TaskContract.from_dict(data)
        row = {"task_id": contract.task_id}
        try:
            response = provider.generate(GOAL, contract)
        except ProviderError as error:
            row.update({"provider_error": str(error), "metadata": error.metadata})
        else:
            (OUT / f"{contract.task_id}.txt").write_text(response.content)
            row.update({"candidate_sha256": hashlib.sha256(response.content.encode()).hexdigest(),
                        "provider": response.to_dict() | {"content": None}})
            gate = evaluator.evaluate(contract, response.content)
            row["jev"] = gate.to_dict()
            row["raw_code"] = not response.content.lstrip().startswith("```")
            if row["raw_code"]:
                code.append(response.content)
        rows.append(row)
        print(json.dumps(row), flush=True)
    if len(code) == len(TASKS):
        (OUT / "combined.mjs").write_text("\n\n".join(code) + "\n")
    (OUT / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
