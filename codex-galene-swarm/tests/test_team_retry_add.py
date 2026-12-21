import os
import tempfile
import unittest

from codex_galene_swarm.team_coordinator import TeamCoordinator
from codex_galene_swarm.team_store import TeamStore
from codex_galene_swarm.models import ProviderResult


class FakeProvider:
    def __init__(self):
        self.call_count = 0

    def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
        self.call_count += 1
        content = f"candidate-{agent}-{task.task_id}-attempt-{self.call_count}"
        return ProviderResult(
            content=content,
            provider_request_id=f"req-{self.call_count}",
            finish_reason="stop",
            completion_tokens=10,
            reasoning_tokens=5,
            latency_ms=1.0,
        )


class TestTeamRetryAdd(unittest.TestCase):
    def test_retry_and_add_flow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "team.db")
            store = TeamStore(db_path)
            provider = FakeProvider()
            coordinator = TeamCoordinator(store, provider, evaluator=None, max_parallel=4)

            # Start board with one analysis task for backend_engineer
            tasks = [
                {
                    "task_id": "t1",
                    "objective": "Analyze backend",
                    "agent_id": "backend_engineer",
                    "depends_on": [],
                }
            ]
            status = coordinator.start("Test goal", tasks, require_jev=False, jev_reviews=0)
            self.assertEqual(status["status"], "active")
            self.assertEqual(status["tasks"]["t1"]["status"], "planned")

            # Advance to candidate_ready
            status = coordinator.advance(status["board_id"])
            self.assertEqual(status["tasks"]["t1"]["status"], "candidate_ready")
            self.assertEqual(status["tasks"]["t1"]["attempts_count"], 1)

            # Get the stored SHA-256 from the latest attempt
            board = coordinator.result(status["board_id"])
            t1_data = board["tasks"]["t1"]
            attempts = t1_data.get("attempts", [])
            self.assertGreater(len(attempts), 0)
            sha = attempts[-1]["sha256"]

            # Reject via feedback
            status = coordinator.feedback(status["board_id"], "t1", False, sha, "needs repair")
            self.assertEqual(status["tasks"]["t1"]["status"], "needs_repair")

            # Call retry
            status = coordinator.retry(status["board_id"], "t1", "retry notes")
            self.assertEqual(status["tasks"]["t1"]["status"], "planned")

            # Advance again
            status = coordinator.advance(status["board_id"])
            self.assertEqual(status["tasks"]["t1"]["status"], "candidate_ready")
            self.assertEqual(status["tasks"]["t1"]["attempts_count"], 2)

            # Accept the second exact hash
            board = coordinator.result(status["board_id"])
            t1_data = board["tasks"]["t1"]
            attempts = t1_data.get("attempts", [])
            sha2 = attempts[-1]["sha256"]
            status = coordinator.feedback(status["board_id"], "t1", True, sha2, "accepted")
            self.assertEqual(status["status"], "complete")
            self.assertEqual(status["tasks"]["t1"]["status"], "accepted")

            # Add a new unit_test_engineer task depending on t1
            new_tasks = [
                {
                    "task_id": "t2",
                    "objective": "Write tests",
                    "agent_id": "unit_test_engineer",
                    "depends_on": ["t1"],
                }
            ]
            status = coordinator.add_tasks(status["board_id"], new_tasks)
            self.assertEqual(status["status"], "active")
            self.assertEqual(status["tasks"]["t2"]["status"], "planned")

            # Advance and assert new task candidate_ready
            status = coordinator.advance(status["board_id"])
            self.assertEqual(status["tasks"]["t2"]["status"], "candidate_ready")


if __name__ == "__main__":
    unittest.main()