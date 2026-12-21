import dataclasses

from .team_roster import AGENTS, AGENTS_BY_ID
from .team_graph import validate_board
from .team_dispatch import advance_board
from .team_feedback import record_feedback, retry_task, cancel_board
from .team_board_edit import add_board_tasks


class TeamCoordinator:
    def __init__(self, store, provider, evaluator=None, max_parallel=4):
        if not isinstance(max_parallel, int) or isinstance(max_parallel, bool) or max_parallel <= 0:
            raise ValueError("max_parallel must be a positive integer")
        self.store = store
        self.provider = provider
        self.evaluator = evaluator
        self.max_parallel = max_parallel

    def roster(self):
        return [dataclasses.asdict(agent) for agent in AGENTS]

    def start(self, goal, tasks, require_jev=True, jev_reviews=1):
        if not isinstance(goal, str) or not goal.strip() or len(goal) > 4000:
            raise ValueError("goal must be nonblank and <=4000 chars")
        if not isinstance(require_jev, bool):
            raise TypeError("require_jev must be bool")
        if isinstance(jev_reviews, bool) or not isinstance(jev_reviews, int) or not (0 <= jev_reviews <= 3):
            raise ValueError("jev_reviews must be integer 0..3")
        if (require_jev or jev_reviews > 0) and self.evaluator is None:
            raise ValueError("evaluator required when require_jev or jev_reviews > 0")
        parsed = validate_board(tasks, set(AGENTS_BY_ID))
        board = self.store.create(goal, parsed, tuple(AGENTS_BY_ID), require_jev, jev_reviews)
        return self.status(board["board_id"])

    def status(self, board_id):
        board = self.store.get(board_id)
        task_summary = {}
        for task_id, task_data in board["tasks"].items():
            attempts = task_data.get("attempts", [])
            contract = task_data.get("contract", {})
            task_summary[task_id] = {
                "status": task_data.get("status"),
                "agent_id": contract.get("agent_id"),
                "attempts_count": len(attempts)
            }
        return {
            "board_id": board["board_id"],
            "goal": board["goal"],
            "status": board["status"],
            "require_jev": board["require_jev"],
            "jev_reviews": board["jev_reviews"],
            "tasks": task_summary
        }

    def result(self, board_id):
        return self.store.get(board_id)

    def advance(self, board_id):
        return advance_board(self, board_id)

    def feedback(self, board_id, task_id, accepted, candidate_sha256, notes):
        return record_feedback(self, board_id, task_id, accepted, candidate_sha256, notes)

    def retry(self, board_id, task_id, notes, agent_id=None):
        return retry_task(self, board_id, task_id, notes, agent_id)

    def cancel(self, board_id):
        return cancel_board(self, board_id)

    def add_tasks(self, board_id, tasks):
        return add_board_tasks(self, board_id, tasks)
