import unittest
from unittest.mock import patch

from mcp import Client

from codex_galene_swarm.server import get_orchestrator, mcp, swarm_start


class McpServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_exposes_swarm_and_team_tools(self) -> None:
        async with Client(mcp) as client:
            response = await client.list_tools()
        names = {tool.name for tool in response.tools}
        self.assertEqual(
            {"swarm_start", "swarm_status", "swarm_result", "swarm_cancel", "team_roster", "team_start", "team_advance", "team_status", "team_result", "team_feedback", "team_retry", "team_add_tasks", "team_cancel"},
            names,
        )

    async def test_team_policy_forces_jev_even_when_client_omits_it(self) -> None:
        with patch("codex_galene_swarm.server.get_orchestrator") as get_orchestrator:
            with patch.dict("os.environ", {"SWARM_REQUIRE_JEV": "1"}):
                swarm_start("goal", [], False)
        self.assertTrue(get_orchestrator.return_value.start.call_args.kwargs["require_jev"])

    async def test_opt_in_wait_keeps_worker_process_alive_until_completion(self) -> None:
        with patch("codex_galene_swarm.server.get_orchestrator") as get_orchestrator:
            get_orchestrator.return_value.start.return_value = {"run_id": "run-1", "status": "running"}
            get_orchestrator.return_value.status.return_value = {"status": "completed"}
            with patch.dict("os.environ", {"SWARM_START_WAIT_SECONDS": "30"}):
                result = swarm_start("goal", [], True)
        self.assertEqual(result["status"], "completed")
        get_orchestrator.return_value.status.assert_called_once_with("run-1")

    async def test_invalid_wait_setting_rejects_before_dispatch(self) -> None:
        with patch("codex_galene_swarm.server.get_orchestrator") as get_orchestrator:
            with patch.dict("os.environ", {"SWARM_START_WAIT_SECONDS": "inf"}):
                with self.assertRaisesRegex(ValueError, "SWARM_START_WAIT_SECONDS"):
                    swarm_start("goal", [], True)
        get_orchestrator.assert_not_called()

    async def test_opt_in_wait_cancels_when_deadline_expires(self) -> None:
        with patch("codex_galene_swarm.server.get_orchestrator") as get_orchestrator:
            get_orchestrator.return_value.start.return_value = {"run_id": "run-2", "status": "running"}
            with patch.dict("os.environ", {"SWARM_START_WAIT_SECONDS": "1"}):
                with patch("codex_galene_swarm.server.time.monotonic", side_effect=[0, 2]):
                    with self.assertRaisesRegex(TimeoutError, "cancelled"):
                        swarm_start("goal", [], True)
        get_orchestrator.return_value.cancel.assert_called_once_with("run-2")

    async def test_team_policy_requires_jev_key_for_remote_judge_at_startup(self) -> None:
        # A remote judge (e.g. TypeSafe) needs an API key; with none, startup fails closed.
        get_orchestrator.cache_clear()
        with patch.dict("os.environ", {
            "SWARM_REQUIRE_JEV": "1",
            "JEV_TYPESAFE_URL": "https://api.typesafe.ai/v1/systemone",
        }, clear=True):
            with self.assertRaisesRegex(ValueError, "TYPESAFE_API_KEY"):
                get_orchestrator()

    async def test_local_judge_requires_no_jev_key_at_startup(self) -> None:
        # The default judge is the local open-source classifier (key-free). With
        # SWARM_REQUIRE_JEV=1 and no TYPESAFE_API_KEY, the Jev gate must pass; any
        # later error must be about the unrelated Galene requirement, not Jev.
        get_orchestrator.cache_clear()
        with patch.dict("os.environ", {"SWARM_REQUIRE_JEV": "1"}, clear=True):
            try:
                get_orchestrator()
            except ValueError as exc:
                self.assertNotIn("TYPESAFE_API_KEY", str(exc))


if __name__ == "__main__":
    unittest.main()
