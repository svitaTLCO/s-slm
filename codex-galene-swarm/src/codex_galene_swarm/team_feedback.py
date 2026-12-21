import hashlib
import re

from .team_roster import AGENTS_BY_ID


def _latest_attempt(task):
    attempts = task.get("attempts") or []
    if not attempts:
        return None
    return attempts[-1]


_SHA256_RE = re.compile(r'^[0-9a-f]{64}$')


def _validate_notes(notes):
    if not isinstance(notes, str) or len(notes) > 4000:
        raise ValueError("notes must be a string of at most 4000 characters")


def _validate_accepted(accepted):
    if not isinstance(accepted, bool):
        raise ValueError("accepted must be a boolean")


def _validate_candidate_sha256(candidate_sha256):
    if not isinstance(candidate_sha256, str) or not _SHA256_RE.match(candidate_sha256):
        raise ValueError("candidate_sha256 must be exactly 64 lowercase hexadecimal characters")


def record_feedback(coordinator, board_id, task_id, accepted, candidate_sha256, notes):
    _validate_accepted(accepted)
    _validate_candidate_sha256(candidate_sha256)
    _validate_notes(notes)
    def mutator(state):
        board = state
        if not board or board.get("status") != "active":
            raise ValueError("board not active")
        tasks = board.get("tasks", {})
        task = tasks.get(task_id)
        if not task or task.get("status") != "candidate_ready":
            raise ValueError("task not candidate_ready")
        latest = _latest_attempt(task)
        if not latest or latest.get("sha256") != candidate_sha256:
            raise ValueError("hash mismatch")
        if accepted:
            task["status"] = "accepted"
            task["feedback"] = notes
            agent_id = task.get("contract", {}).get("agent_id")
            histories = state.setdefault("histories", {})
            history = histories.setdefault(agent_id, [])
            objective = task.get('contract', {}).get('objective', '')
            candidate = (latest.get("candidate") or "")[:4000]
            history.append({"role": "user", "content": objective})
            history.append({"role": "assistant", "content": candidate})
            histories[agent_id] = history[-8:]
            all_accepted = all(t.get("status") == "accepted" for t in tasks.values())
            if all_accepted:
                board["status"] = "complete"
        else:
            task["status"] = "needs_repair"
            task["feedback"] = notes
        return state

    coordinator.store.update(board_id, mutator)
    return coordinator.status(board_id)


def retry_task(coordinator, board_id, task_id, notes, agent_id=None):
    _validate_notes(notes)
    def mutator(state):
        board = state
        if not board or board.get("status") != "active":
            raise ValueError("board not active")
        tasks = board.get("tasks", {})
        task = tasks.get(task_id)
        if not task or task.get("status") not in ("rejected", "failed", "needs_repair"):
            raise ValueError("invalid transition")
        if agent_id is not None and agent_id not in AGENTS_BY_ID:
            raise ValueError("unknown agent")
        if agent_id is not None:
            contract = task.setdefault("contract", {})
            contract["agent_id"] = agent_id
        task["feedback"] = notes
        task["status"] = "planned"
        return state

    coordinator.store.update(board_id, mutator)
    return coordinator.status(board_id)


def cancel_board(coordinator, board_id):
    def mutator(state):
        board = state
        if not board or board.get("status") != "active":
            raise ValueError("board not active")
        board["status"] = "cancelled"
        for task in board.get("tasks", {}).values():
            if task.get("status") in ("planned", "running"):
                task["status"] = "cancelled"
        return state

    coordinator.store.update(board_id, mutator)
    return coordinator.status(board_id)
