"""Run the frozen comparison in Docker. Writes candidates only to container tmp."""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract
from codex_galene_swarm.providers import GaleneProvider, ProviderError, build_worker_prompt


HERE = Path(__file__).resolve().parent
OUT = Path("/tmp/swarm-deep-comparison-v1")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def add_profile(data: dict, profile: str, skill: dict | None = None) -> TaskContract:
    item = {**data, "prompt_profile": profile}
    if skill:
        item.update(skill)
    return TaskContract.from_dict(item)


def tasks_for_arm(manifest: dict, arm: str) -> tuple[str, list[tuple[TaskContract, TaskContract]]]:
    profile = "focused_v1" if arm.endswith("focused") or arm.startswith("refactor_") else "legacy"
    if arm.startswith("broad_"):
        base = TaskContract.from_dict(manifest["track"]["broad"])
        return manifest["goal"], [(base, add_profile(manifest["track"]["broad"], profile))]
    if arm.startswith("split_"):
        return manifest["goal"], [
            (TaskContract.from_dict(data), add_profile(data, profile))
            for data in manifest["track"]["split"]
        ]
    data = manifest["refactor"]["task"]
    skill = manifest["refactor"]["skill"] if arm == "refactor_skill" else None
    return manifest["refactor"]["goal"], [
        (TaskContract.from_dict(data), add_profile(data, profile, skill))
    ]


def main() -> None:
    manifest_bytes = (HERE / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    if manifest["version"] != 1 or manifest["repetitions"] != 3:
        raise ValueError("Unexpected comparison manifest")
    expected_arms = {"broad_legacy", "broad_focused", "split_legacy", "split_focused",
                     "refactor_plain", "refactor_skill"}
    if any(set(order) != expected_arms or len(order) != len(expected_arms)
           for order in manifest["runOrder"]):
        raise ValueError("Run order must balance every arm in each repetition")
    if "--verify" in sys.argv:
        contracts = sum(len(tasks_for_arm(manifest, arm)[1]) for order in manifest["runOrder"] for arm in order)
        print(json.dumps({"manifest_sha256": sha256(manifest_bytes),
                          "checker_sha256": sha256((HERE / "check.mjs").read_bytes()),
                          "runner_sha256": sha256((HERE / "run.py").read_bytes()),
                          "repetitions": manifest["repetitions"], "arms": len(expected_arms),
                          "provider_calls": contracts, "jev_calls_max": contracts}))
        return
    OUT.mkdir(exist_ok=False)
    header = {
        "manifest_sha256": sha256(manifest_bytes),
        "checker_sha256": sha256((HERE / "check.mjs").read_bytes()),
        "runner_sha256": sha256((HERE / "run.py").read_bytes()),
        "provider_model": None,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    provider = GaleneProvider()
    header["provider_model"] = provider.model
    evaluator = JevEvaluator()
    rows: list[dict] = []
    (OUT / "header.json").write_text(json.dumps(header, indent=2) + "\n")
    for repetition, order in enumerate(manifest["runOrder"]):
        for arm in order:
            goal, tasks = tasks_for_arm(manifest, arm)
            for base, worker in tasks:
                directory = OUT / f"rep{repetition}" / arm
                directory.mkdir(parents=True, exist_ok=True)
                row = {
                    "repetition": repetition, "arm": arm, "task_id": base.task_id,
                    "base_contract_sha256": sha256(json.dumps(base.to_dict(), sort_keys=True).encode()),
                    "worker_prompt_sha256": sha256(build_worker_prompt(goal, worker).encode()),
                    "skill_selected": worker.skill_id is not None,
                }
                started = time.perf_counter()
                try:
                    result = provider.generate(goal, worker)
                except ProviderError as error:
                    row["provider_error"] = str(error)
                    row["provider_metadata"] = error.metadata
                    (directory / f"{base.task_id}.txt").write_text("")
                else:
                    (directory / f"{base.task_id}.txt").write_text(result.content)
                    row["candidate_sha256"] = sha256(result.content.encode())
                    row["candidate_chars"] = len(result.content)
                    row["provider"] = {key: value for key, value in result.to_dict().items()
                                       if key != "content"}
                    try:
                        # The same base contract grades both profiles and both skill arms.
                        row["jev"] = evaluator.evaluate(base, result.content).to_dict()
                    except Exception as error:
                        row["jev_error"] = f"{type(error).__name__}: {str(error)[:160]}"
                row["task_wall_ms"] = round((time.perf_counter() - started) * 1000, 3)
                rows.append(row)
                (OUT / "attempts.json").write_text(json.dumps(rows, indent=2) + "\n")
                print(json.dumps(row), flush=True)
    header["ended_at_utc"] = datetime.now(timezone.utc).isoformat()
    (OUT / "header.json").write_text(json.dumps(header, indent=2) + "\n")


if __name__ == "__main__":
    main()
