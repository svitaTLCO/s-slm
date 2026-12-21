import unittest

from codex_galene_swarm.team_execution import run_agent_task
from codex_galene_swarm.team_task import BoardTask
from codex_galene_swarm.team_roster import get_agent
from codex_galene_swarm.models import ProviderResult, GateResult


class FakeProvider:
    def __init__(self, contents):
        self.contents = list(contents)
        self.calls = 0

    def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
        if self.calls >= len(self.contents):
            raise RuntimeError("FakeProvider exhausted")
        content = self.contents[self.calls]
        self.calls += 1
        return ProviderResult(
            content=content,
            provider_request_id='fake',
            finish_reason='stop',
            completion_tokens=1,
            reasoning_tokens=0,
            latency_ms=1.0
        )


class FakeJev:
    def __init__(self):
        self.candidates = []

    def evaluate(self, contract, candidate):
        self.candidates.append(candidate)
        return GateResult(status='passed')


class TestTeamRevisedEmpty(unittest.TestCase):
    def setUp(self):
        self.task = BoardTask.from_dict({
            'task_id': 't',
            'agent_id': 'backend_engineer',
            'objective': 'Work',
            'output_kind': 'code',
            'allowed_files': ['src/a.py']
        })
        self.agent = get_agent('backend_engineer')
        self.history = []
        self.handoffs = []

    def test_empty_revised_response_fails_after_one_draft_jev_review(self):
        valid_draft = "print('hello')"
        blank_revision = "   "
        provider = FakeProvider([valid_draft, blank_revision])
        evaluator = FakeJev()
        result = run_agent_task(
            goal="Test Goal",
            agent=self.agent,
            task=self.task,
            history=self.history,
            handoffs=self.handoffs,
            provider=provider,
            evaluator=evaluator,
            require_jev=True,
            jev_reviews=1
        )
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(provider.calls, 2)
        self.assertEqual(len(evaluator.candidates), 1)
        self.assertIsNone(result['jev_final'])

    def test_valid_revision_passes_with_two_jev_calls(self):
        valid_draft = "print('hello')"
        valid_revision = "print('world')"
        provider = FakeProvider([valid_draft, valid_revision])
        evaluator = FakeJev()
        result = run_agent_task(
            goal="Test Goal",
            agent=self.agent,
            task=self.task,
            history=self.history,
            handoffs=self.handoffs,
            provider=provider,
            evaluator=evaluator,
            require_jev=True,
            jev_reviews=1
        )
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(provider.calls, 2)
        self.assertEqual(len(evaluator.candidates), 2)
        self.assertIsNotNone(result['jev_final'])


if __name__ == '__main__':
    unittest.main()