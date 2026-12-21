import unittest
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

from codex_galene_swarm.team_coordinator import TeamCoordinator
from codex_galene_swarm.team_store import TeamStore
from codex_galene_swarm.models import ProviderResult


class FakeProvider:
    def __init__(self):
        self.entered = threading.Event()
        self.release = threading.Event()
        self.call_count = 0
        self.lock = threading.Lock()

    def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
        with self.lock:
            self.call_count += 1
        self.entered.set()
        self.release.wait(timeout=5.0)
        return ProviderResult(
            content="ok",
            provider_request_id="req-1",
            finish_reason="stop",
            completion_tokens=10,
            reasoning_tokens=0,
            latency_ms=100
        )


class TestTeamOverlapClaim(unittest.TestCase):
    def test_concurrent_advance_cannot_claim_same_agent_twice(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = TeamStore(tmpdir + "/test.db")
            provider = FakeProvider()
            coordinator = TeamCoordinator(
                store=store,
                provider=provider,
                evaluator=None,
                max_parallel=1
            )

            tasks = [
                {
                    "task_id": "t1",
                    "agent_id": "backend_engineer",
                    "objective": "Task one",
                    "depends_on": []
                },
                {
                    "task_id": "t2",
                    "agent_id": "backend_engineer",
                    "objective": "Task two",
                    "depends_on": []
                }
            ]

            status = coordinator.start(
                goal="Test overlap claim",
                tasks=tasks,
                require_jev=False,
                jev_reviews=0
            )
            board_id = status["board_id"]

            executor = ThreadPoolExecutor(max_workers=1)
            first_future = executor.submit(coordinator.advance, board_id)

            self.assertTrue(provider.entered.wait(5), "Provider was not entered within timeout")

            try:
                with self.assertRaises(RuntimeError):
                    coordinator.advance(board_id)
            finally:
                provider.release.set()

            first_future.result(timeout=10)
            executor.shutdown(wait=True)

            self.assertEqual(provider.call_count, 1, f"Provider should be called exactly once, got {provider.call_count}")

            final_status = coordinator.status(board_id)
            task_t2 = final_status["tasks"]["t2"]
            self.assertEqual(task_t2["status"], "planned", f"Task t2 should remain planned, got {task_t2['status']}")


if __name__ == "__main__":
    unittest.main()