import unittest
from codex_galene_swarm.team_graph import validate_board
from codex_galene_swarm.team_roster import AGENTS_BY_ID

def task(task_id, agent_id='backend_engineer', depends_on=None):
    return {
        'task_id': task_id,
        'agent_id': agent_id,
        'objective': 'Work',
        'output_kind': 'analysis',
        'depends_on': depends_on if depends_on is not None else []
    }

class TestTeamGraph(unittest.TestCase):
    def test_roster_size(self):
        self.assertEqual(len(AGENTS_BY_ID), 24)

    def test_six_teams(self):
        teams = set()
        for agent in AGENTS_BY_ID.values():
            teams.add(agent.team)
        self.assertEqual(len(teams), 6)

    def test_valid_forward_reference_order_preserved(self):
        t1 = task('t1')
        t2 = task('t2', depends_on=['t1'])
        board = [t1, t2]
        result = validate_board(board, set(AGENTS_BY_ID))
        self.assertEqual(result[0].task_id, 't1')
        self.assertEqual(result[1].task_id, 't2')

    def test_duplicate_id_raises_value_error(self):
        t1 = task('dup')
        t2 = task('dup')
        with self.assertRaises(ValueError):
            validate_board([t1, t2], set(AGENTS_BY_ID))

    def test_unknown_agent_raises_value_error(self):
        t1 = task('t1', agent_id='nonexistent_agent')
        with self.assertRaises(ValueError):
            validate_board([t1], set(AGENTS_BY_ID))

    def test_unknown_dep_raises_value_error(self):
        t1 = task('t1', depends_on=['missing_task'])
        with self.assertRaises(ValueError):
            validate_board([t1], set(AGENTS_BY_ID))

    def test_self_dep_and_cycle_raise_value_error(self):
        t1 = task('self_dep', depends_on=['self_dep'])
        with self.assertRaises(ValueError):
            validate_board([t1], set(AGENTS_BY_ID))
        
        a = task('a', depends_on=['b'])
        b = task('b', depends_on=['a'])
        with self.assertRaises(ValueError):
            validate_board([a, b], set(AGENTS_BY_ID))

    def test_unsafe_path_raises_value_error(self):
        unsafe = task('unsafe')
        unsafe['output_kind'] = 'code'
        unsafe['allowed_files'] = ['../x.py']
        with self.assertRaises(ValueError):
            validate_board([unsafe], set(AGENTS_BY_ID))

if __name__ == '__main__':
    unittest.main()