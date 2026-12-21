import tempfile
import unittest

from codex_galene_swarm.team_coordinator import TeamCoordinator
from codex_galene_swarm.team_store import TeamStore
from codex_galene_swarm.models import ProviderResult


class FakeProvider:
    def __init__(self):
        self.calls = []

    def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
        self.calls.append({
            "task_id": task.task_id,
            "handoffs": list(handoffs),
        })
        candidate = f"candidate-{task.task_id}"
        return ProviderResult(
            content=candidate,
            provider_request_id=f"req-{task.task_id}",
            finish_reason="stop",
            completion_tokens=10,
            reasoning_tokens=0,
            latency_ms=100.0,
        )


class TestTeamDependency(unittest.TestCase):
    def test_dependency_flow_with_wrong_hash_rejection(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = f"{tmp_dir}/test_team.db"
            store = TeamStore(db_path)
            provider = FakeProvider()
            coordinator = TeamCoordinator(store, provider, evaluator=None, max_parallel=4)

            tasks = [
                {
                    "task_id": "task_first",
                    "objective": "Analyze backend architecture",
                    "agent_id": "backend_engineer",
                    "depends_on": [],
                },
                {
                    "task_id": "task_second",
                    "objective": "Write unit tests based on analysis",
                    "agent_id": "unit_test_engineer",
                    "depends_on": ["task_first"],
                },
            ]

            status = coordinator.start(
                goal="Complete dependency workflow",
                tasks=tasks,
                require_jev=False,
                jev_reviews=0,
            )
            board_id = status["board_id"]

            # First advance: only task_first is eligible (no deps)
            status = coordinator.advance(board_id)
            self.assertEqual(status["tasks"]["task_first"]["status"], "candidate_ready")
            self.assertEqual(status["tasks"]["task_second"]["status"], "planned")

            # Get the exact SHA-256 of the first task's candidate
            board_state = coordinator.result(board_id)
            first_task = board_state["tasks"]["task_first"]
            first_sha = first_task["attempts"][-1]["sha256"]
            first_candidate = first_task["attempts"][-1]["candidate"]

            # Try wrong hash - should raise and not unlock second task
            wrong_sha = "0" * 64
            with self.assertRaises(ValueError):
                coordinator.feedback(board_id, "task_first", True, wrong_sha, "wrong hash")

            # Verify second task is still planned (not unlocked)
            status = coordinator.status(board_id)
            self.assertEqual(status["tasks"]["task_second"]["status"], "planned")

            # Accept with correct hash
            status = coordinator.feedback(board_id, "task_first", True, first_sha, "accepted")
            self.assertEqual(status["tasks"]["task_first"]["status"], "accepted")

            # Second advance: now task_second is eligible
            status = coordinator.advance(board_id)
            self.assertEqual(status["tasks"]["task_second"]["status"], "candidate_ready")

            # Verify the provider call for task_second received the first candidate in handoffs
            second_calls = [c for c in provider.calls if c["task_id"] == "task_second"]
            self.assertEqual(len(second_calls), 1)
            handoffs = second_calls[0]["handoffs"]
            self.assertTrue(any(h.get("task_id") == "task_first" and h.get("candidate") == first_candidate for h in handoffs))


if __name__ == "__main__":
    unittest.main()