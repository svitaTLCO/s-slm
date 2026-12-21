import tempfile
import unittest

from codex_galene_swarm.team_store import TeamStore
from codex_galene_swarm.team_coordinator import TeamCoordinator


class TestTeamRestart(unittest.TestCase):
    def test_running_task_reconciled_to_failed_after_restart(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = f"{tmpdir}/team.db"
            store = TeamStore(db_path)
            coordinator = TeamCoordinator(store, provider=object(), evaluator=None)

            tasks = [
                {
                    "task_id": "task-1",
                    "agent_id": "backend_engineer",
                    "objective": "Analyze backend service",
                    "output_kind": "analysis",
                }
            ]

            result = coordinator.start(
                goal="Test restart reconciliation",
                tasks=tasks,
                require_jev=False,
                jev_reviews=0,
            )

            board_id = result["board_id"]

            def mutator(state):
                state["tasks"]["task-1"]["status"] = "running"

            store.update(board_id, mutator)

            new_store = TeamStore(db_path)
            board_state = new_store.get(board_id)

            task_state = board_state["tasks"]["task-1"]
            self.assertEqual(task_state["status"], "failed")

            attempts = task_state.get("attempts", [])
            self.assertGreaterEqual(len(attempts), 1)
            latest_attempt = attempts[-1]
            self.assertIn("Interruption detected during restart", latest_attempt.get("error", ""))

            self.assertNotIn("candidate_ready", str(board_state))