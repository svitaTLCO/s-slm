import unittest

from codex_galene_swarm.team_execution import run_agent_task
from codex_galene_swarm.team_task import BoardTask
from codex_galene_swarm.team_roster import get_agent
from codex_galene_swarm.models import ProviderResult, GateResult


class FakeProvider:
    def __init__(self):
        self.calls = 0
        self.last_draft = None
        self.last_feedback = None

    def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
        self.calls += 1
        self.last_draft = draft
        self.last_feedback = jev_feedback
        content = 'revised' if draft else 'draft'
        return ProviderResult(
            content=content,
            provider_request_id='fake',
            finish_reason='stop',
            completion_tokens=1,
            reasoning_tokens=0,
            latency_ms=1.0
        )


class FakeJev:
    def __init__(self, raise_error=False):
        self.candidates = []
        self.raise_error = raise_error

    def evaluate(self, contract, candidate):
        self.candidates.append(candidate)
        if self.raise_error:
            raise RuntimeError("Jev failure")
        status = 'passed' if candidate == 'revised' else 'rejected'
        return GateResult(status=status)


class TestTeamExecution(unittest.TestCase):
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

    def test_no_review_generation(self):
        provider = FakeProvider()
        evaluator = FakeJev()
        result = run_agent_task(
            goal="Test Goal",
            agent=self.agent,
            task=self.task,
            history=self.history,
            handoffs=self.handoffs,
            provider=provider,
            evaluator=evaluator,
            require_jev=False,
            jev_reviews=0
        )
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(result['candidate'], 'draft')
        self.assertIn('sha256', result)
        self.assertEqual(provider.calls, 1)
        self.assertEqual(len(evaluator.candidates), 0)

    def test_same_agent_jev_revision(self):
        provider = FakeProvider()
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
        self.assertEqual(result['candidate'], 'revised')
        self.assertEqual(provider.calls, 2)
        self.assertEqual(evaluator.candidates[0], 'draft')
        self.assertEqual(evaluator.candidates[1], 'revised')
        self.assertEqual(len(result['jev_reviews']), 1)

    def test_jev_exception_returns_failed(self):
        provider = FakeProvider()
        evaluator = FakeJev(raise_error=True)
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
        self.assertEqual(result['candidate'], 'draft')
        self.assertIn('sha256', result)
        self.assertEqual(provider.calls, 1)


if __name__ == '__main__':
    unittest.main()
