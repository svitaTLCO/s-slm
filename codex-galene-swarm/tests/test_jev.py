import io
import json
import unittest
from unittest.mock import patch

from codex_galene_swarm.jev import JevEvaluator
from codex_galene_swarm.models import TaskContract


class JevDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.evaluator = JevEvaluator(api_key="test-key", url="https://example.invalid/jev")
        self.contract = TaskContract.from_dict({
            "task_id": "module", "role": "implementer", "objective": "Return a module",
            "acceptance_checks": ["Export makeTrackSamples", "Export nearestTrackPoint"],
            "jev_check_diagnostics": True,
        })

    def test_check_diagnostics_are_returned_without_changing_four_score_policy(self):
        payload = {"answers": {
            "reference_integrity": {"noul": 0.9}, "spec_compliance": {"noul": 0.6},
            "no_scope_creep": {"noul": 0.9}, "code_quality": {"score": 2.0},
            "check_1": {"noul": 0.9}, "check_2": {"noul": 0.3},
        }}
        with patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(payload).encode())) as call:
            result = self.evaluator.evaluate(self.contract, "candidate")
        request = json.loads(call.call_args.args[0].data)
        self.assertEqual("Export makeTrackSamples", self.contract.acceptance_checks[0])
        self.assertIn("check_1", request["questions"])
        self.assertIn("check_2", request["questions"])
        self.assertEqual({"1": 0.9, "2": 0.3}, result.acceptance_diagnostics)
        self.assertEqual("rejected", result.status)

    def test_missing_diagnostic_fails_closed(self):
        payload = {"answers": {"reference_integrity": {"noul": 0.9},
                               "spec_compliance": {"noul": 0.9},
                               "no_scope_creep": {"noul": 0.9},
                               "code_quality": {"score": 2.0}}}
        with patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(payload).encode())):
            with self.assertRaisesRegex(RuntimeError, "omitted an acceptance diagnostic"):
                self.evaluator.evaluate(self.contract, "candidate")

    def test_diagnostic_bounds_are_validated(self):
        with self.assertRaisesRegex(ValueError, "at most eight"):
            TaskContract.from_dict({"task_id": "module", "role": "implementer",
                                    "objective": "Return a module",
                                    "acceptance_checks": ["check"] * 9,
                                    "jev_check_diagnostics": True})
        with self.assertRaisesRegex(ValueError, "must be a boolean"):
            TaskContract.from_dict({"task_id": "module", "role": "implementer",
                                    "objective": "Return a module",
                                    "jev_check_diagnostics": "yes"})


if __name__ == "__main__":
    unittest.main()
