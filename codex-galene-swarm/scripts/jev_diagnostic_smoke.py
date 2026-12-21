"""One live Jev request to verify optional per-check diagnostics."""

import json

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract


def main() -> None:
    contract = TaskContract.from_dict({
        "task_id": "add", "role": "implementer", "objective": "Write an ES module exporting add(a, b)",
        "interfaces": ["export function add(a, b) returns the numeric sum"],
        "allowed_files": ["src/add.js"],
        "acceptance_checks": ["Adds two finite numbers", "Exports only add"],
        "output_kind": "code", "jev_check_diagnostics": True,
    })
    gate = JevEvaluator().evaluate(contract, "export function add(a, b) { return a + b; }")
    print(json.dumps(gate.to_dict()))


if __name__ == "__main__":
    main()
