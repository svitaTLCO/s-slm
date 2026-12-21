"""MCP team API registration for the 24-agent swarm board."""

import os
from dataclasses import asdict
from functools import lru_cache

from .team_store import TeamStore
from .team_provider import GaleneTeamProvider
from .team_coordinator import TeamCoordinator
from .jev import JevEvaluator, judge_configured
from .team_roster import AGENTS


@lru_cache(maxsize=1)
def get_team_coordinator() -> TeamCoordinator:
    store = TeamStore(os.environ.get("SWARM_DB_PATH", "/data/swarm.sqlite3"))
    provider = GaleneTeamProvider(
        base_url=os.environ["GALENE_BASE_URL"],
        api_key=os.environ["GALENE_API_KEY"],
        model=os.environ.get("GALENE_MODEL", "Galene/LLM"),
    )
    evaluator = None
    if judge_configured():
        evaluator = JevEvaluator()
    max_parallel = int(os.environ.get("SWARM_MAX_CONCURRENCY", "4"))
    return TeamCoordinator(store, provider, evaluator, max_parallel)


def register_team_tools(mcp) -> None:
    @mcp.tool()
    def team_roster():
        """Return the full agent roster without requiring credentials."""
        return [asdict(agent) for agent in AGENTS]

    @mcp.tool()
    def team_start(goal: str, tasks: list, require_jev: bool = True, jev_reviews: int = 1):
        """Start a new team board. JEV policy is mandatory and cannot be bypassed."""
        mandatory = os.environ.get("SWARM_REQUIRE_JEV", "0") == "1"
        effective_require_jev = require_jev or mandatory
        coordinator = get_team_coordinator()
        return coordinator.start(goal=goal, tasks=tasks, require_jev=effective_require_jev, jev_reviews=jev_reviews)

    @mcp.tool()
    def team_advance(board_id: str):
        """Advance the specified board to the next step."""
        coordinator = get_team_coordinator()
        return coordinator.advance(board_id)

    @mcp.tool()
    def team_status(board_id: str):
        """Get the current status of a board."""
        coordinator = get_team_coordinator()
        return coordinator.status(board_id)

    @mcp.tool()
    def team_result(board_id: str, task_id: str = None):
        """Get the result for a whole board or a single task with candidate."""
        coordinator = get_team_coordinator()
        board = coordinator.result(board_id)
        if task_id is not None:
            if task_id not in board["tasks"]:
                raise ValueError(f"Task {task_id} not found in board {board_id}")
            return {
                "board_id": board_id,
                "task_id": task_id,
                "task": board["tasks"][task_id],
            }
        return board

    @mcp.tool()
    def team_feedback(board_id: str, task_id: str, accepted: bool, candidate_sha256: str, notes: str):
        """Submit feedback on a task candidate."""
        coordinator = get_team_coordinator()
        return coordinator.feedback(board_id, task_id, accepted, candidate_sha256, notes)

    @mcp.tool()
    def team_retry(board_id: str, task_id: str, notes: str, agent_id: str = None):
        """Retry a failed task, optionally assigning a specific agent."""
        coordinator = get_team_coordinator()
        return coordinator.retry(board_id, task_id, notes, agent_id=agent_id)

    @mcp.tool()
    def team_add_tasks(board_id: str, tasks: list[dict]):
        return get_team_coordinator().add_tasks(board_id, tasks)

    @mcp.tool()
    def team_cancel(board_id: str):
        """Cancel an active board."""
        coordinator = get_team_coordinator()
        return coordinator.cancel(board_id)
