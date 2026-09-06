"""Independent simulator snapshots must agree with replayed event state."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from amhs_simulator.validation_harness import Contract, Event, evaluate, replay, write_artifact


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.contract = Contract('station', 'layout-1', 'demand-1', 'policy-1', 7, 2,
                                 0, 10, 12, ('a',))
        self.events = [Event('1', 1, 'requested', 'a'),
                       Event('2', 2, 'wait_started', 'a', 'loading'),
                       Event('3', 3, 'wait_ended', 'a', 'loading'),
                       Event('4', 5, 'completed', 'a'), Event('5', 12, 'run_closed')]
        self.snapshot = {'time_s': 12, 'jobs': {
            'a': {'requested_s': 1, 'state': 'completed', 'terminal_s': 5}}, 'open_waits': []}

    def test_matching_snapshot_is_preserved_without_replacing_derived_state(self):
        result = evaluate(self.contract, self.events, simulator_snapshot=self.snapshot)
        self.assertEqual(result['gates']['integrity']['status'], 'PASS')
        self.assertEqual(result['simulator_snapshot'], self.snapshot)
        self.assertEqual(result['final_snapshot'], self.snapshot)
        self.assertIsNot(result['final_snapshot'], self.snapshot)

    def test_divergent_jobs_waits_or_time_fail_integrity(self):
        for field, value in [('jobs', {}), ('open_waits', [
                {'job_id': 'a', 'resource_id': 'loading', 'started_s': 2}]), ('time_s', 11)]:
            with self.subTest(field=field):
                snapshot = deepcopy(self.snapshot)
                snapshot[field] = value
                result = evaluate(self.contract, self.events, simulator_snapshot=snapshot)
                self.assertEqual(result['status'], 'FAIL')
                self.assertEqual(result['gates']['integrity']['status'], 'FAIL')
                self.assertEqual(result['gates']['completion']['status'], 'NOT_EVALUATED')
                self.assertEqual(result['final_snapshot'], self.snapshot)

    def test_replay_rechecks_snapshot_even_with_tampered_cached_pass(self):
        result = evaluate(self.contract, self.events)
        result['simulator_snapshot'] = deepcopy(self.snapshot)
        result['simulator_snapshot']['jobs']['a']['state'] = 'unfinished'
        result['status'] = 'PASS'
        result['gates']['integrity']['status'] = 'PASS'
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / 'run.json'
            write_artifact(artifact, result)
            replayed = replay(artifact)
        self.assertEqual(replayed['status'], 'FAIL')
        self.assertEqual(replayed['gates']['integrity']['status'], 'FAIL')
        self.assertEqual(replayed['simulator_snapshot'], result['simulator_snapshot'])

    def test_legacy_artifact_without_snapshot_stays_unchanged(self):
        result = evaluate(self.contract, self.events)
        self.assertNotIn('simulator_snapshot', result)
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / 'legacy.json'
            write_artifact(artifact, result)
            self.assertEqual(replay(artifact), result)


if __name__ == '__main__':
    unittest.main()
