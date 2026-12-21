"""One live focused-profile task through orchestration; prints no candidate."""

import json
import tempfile
import time
from pathlib import Path

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.orchestrator import SwarmOrchestrator
from codex_galene_swarm.providers import GaleneProvider
from codex_galene_swarm.store import RunStore


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        swarm = SwarmOrchestrator(RunStore(str(Path(directory) / "runs.sqlite3")),
                                  GaleneProvider(), JevEvaluator(), max_concurrency=1)
        try:
            started = swarm.start("Build a small JavaScript arithmetic module", [{
                "task_id": "add", "role": "implementer",
                "objective": "Write an ES module exporting add(a, b) for finite numbers",
                "interfaces": ["export function add(a, b) returns the numeric sum"],
                "allowed_files": ["src/add.js"],
                "acceptance_checks": ["Adds two finite numbers", "Exports only add"],
                "output_kind": "code", "prompt_profile": "focused_v1",
                "jev_check_diagnostics": True, "max_tokens": 1200,
            }], require_jev=True)
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                result = swarm.result(started["run_id"])
                if result["status"] in {"completed", "failed", "cancelled"}:
                    task = result["tasks"][0]
                    evidence = task.get("result") or {}
                    print(json.dumps({
                        "run_id": started["run_id"], "task_status": task["status"],
                        "prompt_profile": task["contract"].get("prompt_profile"),
                        "jev_check_diagnostics": task["contract"].get("jev_check_diagnostics"),
                        "provider": {key: value for key, value in evidence.get("provider", {}).items()
                                     if key != "content"},
                        "jev": evidence.get("jev"), "repair_hint": evidence.get("repair_hint"),
                        "error": task.get("error"),
                    }))
                    return
                time.sleep(0.1)
            raise TimeoutError("Focused smoke did not finish in 180 seconds")
        finally:
            swarm.close()


if __name__ == "__main__":
    main()
