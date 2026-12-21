import tempfile
import threading
import unittest

from codex_galene_swarm.team_coordinator import TeamCoordinator
from codex_galene_swarm.team_store import TeamStore
from codex_galene_swarm.models import ProviderResult


class TestTeamCancelRace(unittest.TestCase):
    def test_cancel_while_provider_in_flight(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = f"{tmp_dir}/test.db"
            store = TeamStore(db_path)
            entered = threading.Event()
            release = threading.Event()

            class FakeProvider:
                def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
                    entered.set()
                    release.wait(timeout=5.0)
                    return ProviderResult(
                        content="valid text",
                        provider_request_id="req-1",
                        finish_reason="stop",
                        completion_tokens=10,
                        reasoning_tokens=0,
                        latency_ms=100,
                    )

            coordinator = TeamCoordinator(store, FakeProvider())
            board = coordinator.start(
                goal="test goal",
                tasks=[{
                    "task_id": "t1",
                    "objective": "do work",
                    "agent_id": "backend_engineer",
                    "depends_on": [],
                }],
                require_jev=False,
                jev_reviews=0,
            )
            board_id = board["board_id"]

            error_holder = []

            def run_advance():
                try:
                    coordinator.advance(board_id)
                except Exception as e:
                    error_holder.append(e)

            thread = threading.Thread(target=run_advance)
            thread.start()

            try:
                self.assertTrue(entered.wait(timeout=5.0), "provider did not enter in time")
                cancel_status = coordinator.cancel(board_id)
                self.assertEqual(cancel_status["status"], "cancelled")
            finally:
                release.set()
                thread.join(timeout=10.0)
                self.assertFalse(thread.is_alive(), "advance thread did not finish")
                if error_holder:
                    raise error_holder[0]

            final_board = coordinator.result(board_id)
            self.assertEqual(final_board["status"], "cancelled")
            task = final_board["tasks"]["t1"]
            self.assertEqual(task["status"], "cancelled")
            self.assertNotIn("candidate_ready", [a.get("status") for a in task.get("attempts", [])])
            self.assertEqual(len(task.get("attempts", [])), 0)