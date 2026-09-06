"""Replay evidence gates fleet promotion."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from amhs_simulator.validation_harness import Contract, Event, evaluate, write_artifact
from amhs_simulator.validation_plan import FleetValidationPlan


class ValidationPromotionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.contract = Contract(
            scenario_id='normal', layout_version='layout-1', demand_version='demand-1',
            policy_version='reference', seed=7, fleet_size=2,
            measurement_start_s=0, measurement_end_s=100, drain_end_s=120,
            expected_job_ids=('job',), safety_monitors=('collision', 'carrier_loss', 'deadlock'),
            min_throughput_per_hour=36, max_job_p95_s=9, max_bottleneck_p95_s=2)
        self.events = [Event('request', 1, 'requested', 'job'),
                       Event('wait', 2, 'wait_started', 'job', 'crossing'),
                       Event('ready', 4, 'wait_ended', 'job', 'crossing'),
                       Event('complete', 10, 'completed', 'job'),
                       Event('close', 120, 'run_closed')]

    def artifact(self, name='run', contract=None, events=None, cached=None):
        result = evaluate(contract or self.contract, self.events if events is None else events)
        if cached:
            result.update(cached)
        path = self.directory / (name + '.json')
        write_artifact(path, result)
        return path

    def test_passing_replays_follow_default_and_custom_stages(self):
        self.assertEqual(evaluate(self.contract, self.events)['status'], 'PASS')
        for stages in ((2, 4, 8, 16), (2, 4, 6, 8, 10, 12)):
            with self.subTest(stages=stages):
                plan = FleetValidationPlan() if stages[-1] == 16 else FleetValidationPlan(stages=stages)
                for index, fleet in enumerate(stages):
                    path = self.artifact(f'{stages[-1]}-{fleet}', replace(self.contract, fleet_size=fleet))
                    self.assertEqual(plan.current_fleet_size, fleet)
                    expected = stages[index + 1] if index + 1 < len(stages) else None
                    self.assertEqual(plan.advance_after_replay(path), expected)
                    self.assertEqual(plan.current_fleet_size, expected or fleet)
                self.assertIsNone(plan.advance_after_replay(path))
                self.assertEqual(plan.current_fleet_size, stages[-1])

    def test_failed_or_incomplete_gates_leave_fleet_unchanged(self):
        cases = [('integrity', self.contract, self.events[:-1], 'FAIL'),
                 ('missing-sla', replace(self.contract, max_job_p95_s=None), self.events, 'NOT_EVALUATED'),
                 ('missing-monitors', replace(self.contract, safety_monitors=()), self.events, 'NOT_EVALUATED')]
        cases += [(kind, self.contract,
                   self.events[:-1] + [Event(kind, 20, kind), self.events[-1]], 'FAIL')
                  for kind in ('collision', 'carrier_loss', 'deadlock')]
        for name, contract, events, status in cases:
            with self.subTest(name=name):
                self.assertEqual(evaluate(contract, events)['status'], status)
                plan = FleetValidationPlan()
                with self.assertRaises(ValueError):
                    plan.advance_after_replay(self.artifact(name, contract, events))
                self.assertEqual(plan.current_fleet_size, 2)

    def test_wrong_fleet_and_reused_previous_stage_evidence_are_rejected(self):
        plan = FleetValidationPlan()
        wrong = self.artifact('wrong', replace(self.contract, fleet_size=4))
        with self.assertRaises(ValueError):
            plan.advance_after_replay(wrong)
        self.assertEqual(plan.current_fleet_size, 2)
        current = self.artifact()
        self.assertEqual(plan.advance_after_replay(current), 4)
        with self.assertRaises(ValueError):
            plan.advance_after_replay(current)
        self.assertEqual(plan.current_fleet_size, 4)

    def test_cached_verdicts_cannot_override_replayed_evidence(self):
        for actual_pass in (False, True):
            with self.subTest(actual_pass=actual_pass):
                cached_status = 'FAIL' if actual_pass else 'PASS'
                path = self.artifact(str(actual_pass), events=self.events if actual_pass else self.events[:-1],
                                     cached={'status': cached_status, 'metrics': {'completion_rate': 1},
                                             'gates': {'integrity': {'status': cached_status}}})
                plan = FleetValidationPlan()
                if actual_pass:
                    self.assertEqual(plan.advance_after_replay(path), 4)
                else:
                    with self.assertRaises(ValueError):
                        plan.advance_after_replay(path)
                    self.assertEqual(plan.current_fleet_size, 2)

    def test_unreadable_or_invalid_artifacts_leave_fleet_unchanged(self):
        broken = self.directory / 'broken.json'
        broken.write_text('{', encoding='utf-8')
        schema = self.artifact('schema', cached={'schema_version': 99})
        for path, error in ((self.directory / 'missing.json', OSError), (broken, ValueError), (schema, ValueError)):
            with self.subTest(path=path.name):
                plan = FleetValidationPlan()
                with self.assertRaises(error):
                    plan.advance_after_replay(path)
                self.assertEqual(plan.current_fleet_size, 2)


if __name__ == '__main__':
    unittest.main()
