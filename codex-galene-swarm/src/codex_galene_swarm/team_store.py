import os
import sqlite3
import uuid
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Callable

from .team_task import BoardTask


class TeamStore:
    def __init__(self, path: str):
        self.path = Path(path)
        if not self.path.parent.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)

        # Ensure file permissions 0600 for DB, WAL, SHM
        if self.path.exists():
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass

        conn = self._connect()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS team_boards (
                    board_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.commit()
            self._reconcile_running_tasks(conn)
        finally:
            conn.close()
        self._set_file_permissions()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path), timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _set_file_permissions(self):
        """Ensure DB, WAL, and SHM files have mode 0600."""
        base = self.path
        for suffix in ['', '-wal', '-shm']:
            f = Path(str(base) + suffix)
            if f.exists():
                try:
                    os.chmod(f, 0o600)
                except OSError:
                    pass

    def _reconcile_running_tasks(self, conn: sqlite3.Connection):
        """Reconcile any task status='running' to 'failed' on restart."""
        cursor = conn.execute("SELECT board_id, state_json FROM team_boards")
        rows = cursor.fetchall()
        now = datetime.now(timezone.utc).isoformat()

        for board_id, state_json in rows:
            state = json.loads(state_json)
            modified = False
            for task_id, task_state in state.get('tasks', {}).items():
                if task_state.get('status') == 'running':
                    task_state['status'] = 'failed'
                    error_msg = {
                        "error": "Interruption detected during restart",
                        "timestamp": now
                    }
                    if 'attempts' not in task_state:
                        task_state['attempts'] = []
                    task_state['attempts'].append(error_msg)
                    modified = True

            if modified:
                state['updated_at'] = now
                new_state_json = json.dumps(state)
                conn.execute(
                    "UPDATE team_boards SET state_json=?, updated_at=? WHERE board_id=?",
                    (new_state_json, now, board_id)
                )

        if rows:
            conn.commit()
            self._set_file_permissions()

    def create(self, goal: str, tasks: tuple[BoardTask, ...], agent_ids: tuple[str, ...], 
               require_jev: bool, jev_reviews: int) -> dict:
        board_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        tasks_dict = {}
        for task in tasks:
            task_id = task.task_id
            tasks_dict[task_id] = {
                "contract": task.to_dict(),
                "status": "planned",
                "attempts": [],
                "feedback": "",
            }

        histories = {agent_id: [] for agent_id in agent_ids}

        state = {
            "board_id": board_id,
            "goal": goal,
            "status": "active",
            "require_jev": require_jev,
            "jev_reviews": jev_reviews,
            "tasks": tasks_dict,
            "histories": histories,
            "updated_at": now
        }

        state_json = json.dumps(state)

        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO team_boards (board_id, state_json, updated_at) VALUES (?, ?, ?)",
                    (board_id, state_json, now)
                )
        finally:
            conn.close()

        self._set_file_permissions()
        return state

    def get(self, board_id: str) -> dict:
        conn = self._connect()
        try:
            cursor = conn.execute(
                "SELECT state_json FROM team_boards WHERE board_id=?",
                (board_id,)
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError(f"Board {board_id} not found")
            return json.loads(row[0])
        finally:
            conn.close()

    def update(self, board_id: str, mutator: Callable[[dict], None]) -> dict:
        conn = self._connect()
        try:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    cursor = conn.execute(
                        "SELECT state_json FROM team_boards WHERE board_id=?",
                        (board_id,)
                    )
                    row = cursor.fetchone()
                    if row is None:
                        raise ValueError(f"Board {board_id} not found")

                    state = json.loads(row[0])
                    mutator(state)

                    now = datetime.now(timezone.utc).isoformat()
                    state['updated_at'] = now
                    state_json = json.dumps(state)

                    conn.execute(
                        "UPDATE team_boards SET state_json=?, updated_at=? WHERE board_id=?",
                        (state_json, now, board_id)
                    )
                    conn.commit()
                except Exception as e:
                    conn.rollback()
                    raise e
        finally:
            conn.close()

        self._set_file_permissions()
        return state

    def close(self):
        pass