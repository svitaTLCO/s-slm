import tempfile
import unittest

from codex_galene_swarm.team_coordinator import TeamCoordinator
from codex_galene_swarm.team_store import TeamStore
from codex_galene_swarm.models import ProviderResult, GateResult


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


class FakeEvaluator:
    def __init__(self):
        self.call_count = 0

    def evaluate(self, contract, candidate):
        self.call_count += 1
        if self.call_count == 1:
            return GateResult(status="rejected")
        return GateResult(status="passed")


class TestTeamJevBlock(unittest.TestCase):
    def test_jev_rejection_blocks_successor_and_retry_unlocks(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = f"{tmp_dir}/test_team.db"
            store = TeamStore(db_path)
            provider = FakeProvider()
            evaluator = FakeEvaluator()
            coordinator = TeamCoordinator(store, provider, evaluator=evaluator, max_parallel=4)

            tasks = [
                {
                    "task_id": "t1",
                    "objective": "Backend engineer work",
                    "agent_id": "backend_engineer",
                    "depends_on": [],
                },
                {
                    "task_id": "t2",
                    "objective": "Unit test engineer work",
                    "agent_id": "unit_test_engineer",
                    "depends_on": ["t1"],
                },
            ]

            status = coordinator.start(
                goal="Complete JEV workflow",
                tasks=tasks,
                require_jev=True,
                jev_reviews=0,
            )
            board_id = status["board_id"]

            # First advance: t1 is eligible, t2 is planned (blocked by dependency)
            status = coordinator.advance(board_id)
            self.assertEqual(status["tasks"]["t1"]["status"], "rejected")
            self.assertEqual(status["tasks"]["t2"]["status"], "planned")

            # Verify t1's latest attempt has jev_final with rejected status
            board_state = coordinator.result(board_id)
            t1_data = board_state["tasks"]["t1"]
            self.assertEqual(t1_data["status"], "rejected")
            attempts = t1_data.get("attempts", [])
            self.assertGreater(len(attempts), 0)
            last_attempt = attempts[-1]
            self.assertIn("jev_final", last_attempt)
            self.assertEqual(last_attempt["jev_final"]["status"], "rejected")

            # Second advance: t2 must NOT run because t1 is not accepted
            status = coordinator.advance(board_id)
            self.assertEqual(status["tasks"]["t2"]["status"], "planned")
            # t1 should still be rejected (no new attempt without retry)
            self.assertEqual(status["tasks"]["t1"]["status"], "rejected")

            # Retry t1
            status = coordinator.retry(board_id, "t1", "retry after rejection")
            self.assertEqual(status["tasks"]["t1"]["status"], "planned")

            # Advance again: t1 should now reach candidate_ready (evaluator passes on second call)
            status = coordinator.advance(board_id)
            self.assertEqual(status["tasks"]["t1"]["status"], "candidate_ready")
            self.assertEqual(status["tasks"]["t2"]["status"], "planned")

            # Get the exact SHA-256 of t1's candidate
            board_state = coordinator.result(board_id)
            t1_attempts = board_state["tasks"]["t1"]["attempts"]
            t1_sha = t1_attempts[-1]["sha256"]

            # Accept t1 with correct hash
            status = coordinator.feedback(board_id, "t1", True, t1_sha, "accepted")
            self.assertEqual(status["tasks"]["t1"]["status"], "accepted")

            # Advance t2 to candidate_ready
            status = coordinator.advance(board_id)
            self.assertEqual(status["tasks"]["t2"]["status"], "candidate_ready")

            # Verify no external calls were made (provider only called for local generation)
            # The provider calls should only be for t1 (twice: initial + retry) and t2 (once)
            t1_calls = [c for c in provider.calls if c["task_id"] == "t1"]
            t2_calls = [c for c in provider.calls if c["task_id"] == "t2"]
            self.assertEqual(len(t1_calls), 2)
            self.assertEqual(len(t2_calls), 1)


if __name__ == "__main__":
    unittest.main()