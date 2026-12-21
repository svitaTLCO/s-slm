from .team_graph import validate_board, BoardTask
from .team_roster import AGENTS_BY_ID


def add_board_tasks(coordinator, board_id, new_tasks: list[dict]) -> dict:
    if not isinstance(new_tasks, list) or not new_tasks:
        raise ValueError("new_tasks must be a non-empty list")

    def mutator(state):
        if state['status'] not in ('active', 'complete'):
            raise ValueError(f"Board status {state['status']} is not editable")

        existing_contracts = [row['contract'] for row in state['tasks'].values()]
        combined = existing_contracts + new_tasks
        validate_board(combined, set(AGENTS_BY_ID))

        for task_dict in new_tasks:
            task = BoardTask.from_dict(task_dict)
            task_id = task.task_id
            if task_id not in state['tasks']:
                state['tasks'][task_id] = {
                    'contract': task.to_dict(),
                    'status': 'planned',
                    'attempts': [],
                    'feedback': ''
                }

        state['status'] = 'active'
        return state

    coordinator.store.update(board_id, mutator)
    return coordinator.status(board_id)