"""Paired, exploratory Galene/Jev prompt probe. Run in Docker; never print code."""

import hashlib
import json
from dataclasses import replace
from pathlib import Path

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract
from codex_galene_swarm.providers import GaleneProvider, ProviderError, build_worker_prompt


FIXTURE = Path("/app/pilot/circuit-sprint-3d/contracts-small.json")
OUT = Path("/tmp/prompt-profile-probe")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> None:
    fixture = json.loads(FIXTURE.read_text())
    contract = TaskContract.from_dict(next(item for item in fixture["tasks"] if item["task_id"] == "track-math"))
    provider = GaleneProvider()
    evaluator = JevEvaluator()
    OUT.mkdir(exist_ok=True)
    summary = []
    for profile in ("legacy", "focused_v1"):
        worker_contract = replace(contract, prompt_profile=profile)
        prompt = build_worker_prompt(fixture["goal"], worker_contract)
        row = {"profile": profile, "contract_sha256": digest(json.dumps(contract.to_dict(), sort_keys=True)),
               "prompt_sha256": digest(prompt), "prompt_chars": len(prompt)}
        try:
            candidate = provider.generate(fixture["goal"], worker_contract)
        except ProviderError as error:
            row.update({"provider_error": str(error), "provider_metadata": error.metadata})
        else:
            (OUT / f"{profile}.txt").write_text(candidate.content)
            row.update({"candidate_sha256": digest(candidate.content),
                        "candidate_chars": len(candidate.content),
                        "provider": candidate.to_dict() | {"content": None}})
            gate = evaluator.evaluate(contract, candidate.content)
            row["jev"] = gate.to_dict()
        summary.append(row)
        print(json.dumps(row), flush=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
