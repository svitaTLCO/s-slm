import unittest

from codex_galene_swarm.team_execution import run_agent_task
from codex_galene_swarm.team_task import BoardTask
from codex_galene_swarm.team_roster import get_agent
from codex_galene_swarm.models import ProviderResult, GateResult


class FakeProvider:
    def __init__(self, content):
        self.content = content
        self.calls = 0

    def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
        self.calls += 1
        return ProviderResult(
            content=self.content,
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


class TestTeamInitialEmpty(unittest.TestCase):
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

    def test_initial_empty_content_fails_before_jev(self):
        for content in [None, '', '   ']:
            with self.subTest(content=content):
                provider = FakeProvider(content)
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
                    jev_reviews=0
                )
                self.assertEqual(result['status'], 'failed')
                self.assertIsNone(result['candidate'])
                self.assertIsNone(result['sha256'])
                self.assertEqual(provider.calls, 1)
                self.assertEqual(len(evaluator.candidates), 0)
                self.assertEqual(len(result['jev_reviews']), 0)
                self.assertIsNone(result['jev_final'])

    def test_whole_code_fence_behavior(self):
        empty_fence = "```\n\n```"
        valid_fence = "```\nprint('hello')\n```"

        provider_empty = FakeProvider(empty_fence)
        evaluator_empty = FakeJev()
        result_empty = run_agent_task(
            goal="Test Goal",
            agent=self.agent,
            task=self.task,
            history=self.history,
            handoffs=self.handoffs,
            provider=provider_empty,
            evaluator=evaluator_empty,
            require_jev=True,
            jev_reviews=0
        )
        self.assertEqual(result_empty['status'], 'failed')
        self.assertIsNone(result_empty['candidate'])
        self.assertEqual(len(evaluator_empty.candidates), 0)

        provider_valid = FakeProvider(valid_fence)
        evaluator_valid = FakeJev()
        result_valid = run_agent_task(
            goal="Test Goal",
            agent=self.agent,
            task=self.task,
            history=self.history,
            handoffs=self.handoffs,
            provider=provider_valid,
            evaluator=evaluator_valid,
            require_jev=True,
            jev_reviews=0
        )
        self.assertEqual(result_valid['status'], 'passed')
        self.assertIsNotNone(result_valid['candidate'])
        self.assertEqual(len(evaluator_valid.candidates), 1)

    def test_malformed_provider_result_fails_before_jev(self):
        # Case 1: object() has no content attribute
        class NoContentProvider:
            def __init__(self):
                self.calls = 0

            def generate(self, agent, task, history, handoffs, draft=None, jev_feedback=None):
                self.calls += 1
                return object()

        provider_no_attr = NoContentProvider()
        evaluator_no_attr = FakeJev()
        result_no_attr = run_agent_task(
            goal="Test Goal",
            agent=self.agent,
            task=self.task,
            history=self.history,
            handoffs=self.handoffs,
            provider=provider_no_attr,
            evaluator=evaluator_no_attr,
            require_jev=True,
            jev_reviews=0
        )
        self.assertEqual(result_no_attr['status'], 'failed')
        self.assertIsNone(result_no_attr['candidate'])
        self.assertIsNone(result_no_attr['sha256'])
        self.assertEqual(len(evaluator_no_attr.candidates), 0)

        # Case 2: non-string content (42)
        provider_non_str = FakeProvider(content=42)
        evaluator_non_str = FakeJev()
        result_non_str = run_agent_task(
            goal="Test Goal",
            agent=self.agent,
            task=self.task,
            history=self.history,
            handoffs=self.handoffs,
            provider=provider_non_str,
            evaluator=evaluator_non_str,
            require_jev=True,
            jev_reviews=0
        )
        self.assertEqual(result_non_str['status'], 'failed')
        self.assertIsNone(result_non_str['candidate'])
        self.assertIsNone(result_non_str['sha256'])
        self.assertEqual(len(evaluator_non_str.candidates), 0)


if __name__ == '__main__':
    unittest.main()