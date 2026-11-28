"""Behavioral contract, KPI, replay and CLI tests for the AMHS harness."""
import dataclasses
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from amhs_simulator.validation_harness import Contract, Event, evaluate, compare_runs, write_artifact, replay


def contract(**changes):
    values = dict(scenario_id='normal', layout_version='layout-1', demand_version='demand-1',
                  policy_version='reference', seed=7, fleet_size=12, measurement_start_s=10,
                  measurement_end_s=110, drain_end_s=130, expected_job_ids=('a', 'b'),
                  safety_monitors=('collision', 'carrier_loss', 'deadlock'))
    values.update(changes)
    return Contract(**values)


def event(index, time, kind, job_id=None, resource_id=None):
    return Event(str(index), time, kind, job_id, resource_id)


def successful_events():
    return [event(1, 10, 'requested', 'a'), event(2, 11, 'requested', 'b'),
            event(3, 12, 'wait_started', 'a', 'crossing'), event(4, 14, 'wait_ended', 'a', 'crossing'),
            event(5, 20, 'completed', 'a'), event(6, 30, 'completed', 'b'), event(7, 130, 'run_closed')]


class HarnessTests(unittest.TestCase):
    def test_success_metrics_and_unconfigured_slas(self):
        result = evaluate(contract(), successful_events())
        self.assertEqual(result['metrics']['completion_rate'], 1)
        self.assertEqual(result['metrics']['transport_throughput_per_hour'], 72)
        self.assertEqual(result['metrics']['completed_job_p95_s'], 19)
        self.assertEqual(result['metrics']['bottleneck_wait_p95_s'], 2)
        self.assertEqual(result['gates']['completion']['status'], 'PASS')
        self.assertEqual(result['gates']['job_p95']['status'], 'NOT_EVALUATED')
        self.assertEqual(result['status'], 'NOT_EVALUATED')

    def test_configured_sla_boundaries(self):
        configuration = contract(min_throughput_per_hour=72, max_job_p95_s=19, max_bottleneck_p95_s=2)
        self.assertEqual(evaluate(configuration, successful_events())['status'], 'PASS')
        self.assertEqual(evaluate(dataclasses.replace(configuration, max_job_p95_s=18), successful_events())['status'], 'FAIL')

    def test_unsuccessful_jobs_remain_in_denominator_and_censor_latency(self):
        for terminal in ('failed', 'cancelled', 'rejected', None):
            events = successful_events()
            events[5:6] = [] if terminal is None else [event(6, 30, terminal, 'b')]
            result = evaluate(contract(max_job_p95_s=30), events)
            self.assertEqual(result['metrics']['completion_rate'], .5)
            self.assertEqual(result['metrics'][terminal or 'unfinished'], 1)
            self.assertEqual(result['gates']['job_p95']['status'], 'NOT_EVALUATED')
            self.assertEqual(result['status'], 'FAIL')

    def test_half_open_cohort_drain_and_throughput_windows(self):
        events = [event(1, 5, 'requested', 'warm'), event(2, 10, 'requested', 'a'),
                  event(3, 11, 'completed', 'warm'), event(4, 109, 'requested', 'b'),
                  event(5, 110, 'completed', 'a'), event(6, 110, 'requested', 'next'),
                  event(7, 130, 'completed', 'b'), event(8, 130, 'run_closed')]
        result = evaluate(contract(), events)
        self.assertEqual(result['metrics']['requested'], 2)
        self.assertEqual(result['metrics']['completion_rate'], 1)
        self.assertEqual(result['metrics']['transport_throughput_per_hour'], 36)

    def test_empty_cohort_cannot_pass(self):
        result = evaluate(contract(expected_job_ids=()), [event(1, 130, 'run_closed')])
        self.assertIsNone(result['metrics']['completion_rate'])
        self.assertEqual(result['gates']['completion']['status'], 'NOT_EVALUATED')

    def test_exact_99_percent(self):
        ids = tuple(str(i) for i in range(100))
        events = [event('r'+j, 10, 'requested', j) for j in ids]
        events += [event('c'+j, 20, 'completed', j) for j in ids[:-1]] + [event('close', 130, 'run_closed')]
        self.assertEqual(evaluate(contract(expected_job_ids=ids), events)['gates']['completion']['status'], 'PASS')

    def test_invalid_telemetry_fails_integrity(self):
        base = successful_events()
        cases = [base[:-1], base + [base[-1]], [event(1, 10, 'completed', 'a')] + base[1:],
                 base[:5] + [event(6, 30, 'completed', 'a')] + base[6:], [base[1], base[0]] + base[2:],
                 [event(1, float('nan'), 'requested', 'a')] + base[1:],
                 [event(1, -1, 'requested', 'a')] + base[1:],
                 base[:6] + [event(7, 129, 'run_closed')], base[:6] + [event(7, 131, 'run_closed')],
                 base[:5] + [event(6, 30, 'unknown', 'b')] + base[6:],
                 [base[0], event(2, 11, 'requested', 'a')] + base[2:],
                 base[:3] + [event(4, 14, 'wait_ended', 'a', 'other')] + base[4:]]
        for events in cases:
            with self.subTest(events=events):
                self.assertEqual(evaluate(contract(), events)['gates']['integrity']['status'], 'FAIL')

    def test_manifest_detects_missing_request(self):
        self.assertEqual(evaluate(contract(expected_job_ids=('a', 'b', 'lost')), successful_events())['status'], 'FAIL')

    def test_safety_incidents_and_missing_monitors(self):
        for kind in ('collision', 'carrier_loss', 'deadlock'):
            events = successful_events()[:-1] + [event(8, 40, kind), event(7, 130, 'run_closed')]
            self.assertEqual(evaluate(contract(), events)['gates']['safety']['status'], 'FAIL')
        self.assertEqual(evaluate(contract(safety_monitors=()), successful_events())['gates']['safety']['status'], 'NOT_EVALUATED')

    def test_open_wait_censors_bottleneck_gate(self):
        result = evaluate(contract(max_bottleneck_p95_s=100), successful_events()[:3] + [event(7, 130, 'run_closed')])
        self.assertEqual(result['metrics']['unfinished_waits'], 1)
        self.assertEqual(result['gates']['bottleneck_p95']['status'], 'NOT_EVALUATED')

    def test_invalid_contract(self):
        for changes in ({'fleet_size': 0}, {'fleet_size': True}, {'seed': 1.5}, {'measurement_end_s': 10},
                        {'drain_end_s': 100}, {'completion_target': 1.1}, {'measurement_start_s': -1},
                        {'max_job_p95_s': float('inf')}, {'min_throughput_per_hour': -1},
                        {'expected_job_ids': ('a', 'a')}, {'scenario_id': ''}, {'safety_monitors': ('imaginary',)}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                contract(**changes)

    def test_comparison_requires_identical_conditions(self):
        reference = evaluate(contract(), successful_events())
        candidate = evaluate(contract(policy_version='candidate'), successful_events())
        self.assertEqual(compare_runs(reference, candidate)['deltas']['bottleneck_wait_p95_s'], 0)
        for change in ({'seed': 8}, {'fleet_size': 8}, {'demand_version': 'new'}):
            self.assertEqual(compare_runs(reference, evaluate(contract(**change), successful_events()))['status'], 'NOT_EVALUATED')

    def test_artifact_is_deterministic_replayable_and_preserves_existing_data(self):
        result = evaluate(contract(), successful_events())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.json'
            write_artifact(path, result)
            first = path.read_bytes()
            self.assertEqual(replay(path), result)
            write_artifact(path, result)
            self.assertEqual(first, path.read_bytes())
            with self.assertRaises(FileExistsError):
                write_artifact(path, evaluate(contract(seed=9), successful_events()))

    def test_cli_exit_code_and_json_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.json'
            write_artifact(path, evaluate(contract(), successful_events()))
            completed = subprocess.run([sys.executable, '-m', 'amhs_simulator.validation_harness', str(path)],
                                       capture_output=True, text=True, check=False)
            self.assertEqual(completed.returncode, 2, completed.stderr)
            self.assertEqual(json.loads(completed.stdout)['status'], 'NOT_EVALUATED')

    def test_rare_slow_resource_is_not_hidden_by_busy_fast_resource(self):
        events = [event('request', 10, 'requested', 'a')]
        for i in range(25):
            events += [event('s'+str(i), 11+i, 'wait_started', 'a', 'fast'),
                       event('e'+str(i), 11.5+i, 'wait_ended', 'a', 'fast')]
        events += [event('slow-start', 40, 'wait_started', 'a', 'slow'),
                   event('slow-end', 60, 'wait_ended', 'a', 'slow'),
                   event('done', 61, 'completed', 'a'), event('close', 130, 'run_closed')]
        result = evaluate(contract(expected_job_ids=('a',), max_bottleneck_p95_s=10), events)
        self.assertEqual(result['metrics']['bottleneck_wait_p95_s'], 20)
        self.assertEqual(result['gates']['bottleneck_p95']['status'], 'FAIL')

    def test_bad_job_and_wait_transitions_are_rejected(self):
        base = successful_events()
        cases = [[event(1, 10, 'requested')] + base[1:],
                 base[:2] + [event(3, 12, 'wait_started', 'a')] + base[3:],
                 base[:3] + [event(4, 13, 'wait_started', 'a', 'crossing')] + base[3:],
                 base[:3] + [event(4, 14, 'completed', 'a')] + base[4:],
                 base[:-1] + [event(7, 130, 'run_closed', 'a')]]
        for events in cases:
            self.assertEqual(evaluate(contract(), events)['status'], 'FAIL')
        with self.assertRaises(TypeError):
            evaluate(contract(), [{}])

    def test_comparison_rejects_invalid_and_censored_runs(self):
        reference = evaluate(contract(), successful_events())
        invalid = evaluate(contract(), successful_events()[:-1])
        self.assertEqual(compare_runs(reference, invalid)['status'], 'NOT_EVALUATED')
        ids = tuple(str(i) for i in range(100))
        events = [event('r'+j, 10, 'requested', j) for j in ids]
        events += [event('c'+j, 20, 'completed', j) for j in ids[:-1]] + [event('close', 130, 'run_closed')]
        censored = evaluate(contract(expected_job_ids=ids), events)
        self.assertEqual(compare_runs(censored, censored)['status'], 'NOT_EVALUATED')

    def test_failure_artifacts_preserve_non_finite_telemetry_as_valid_json(self):
        events = [event(1, float('nan'), 'requested', 'a')] + successful_events()[1:]
        result = evaluate(contract(), events)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'failed.json'
            write_artifact(path, result)
            self.assertEqual(replay(path), result)

    def test_cli_pass_fail_and_invalid_file(self):
        with tempfile.TemporaryDirectory() as directory:
            for name, configuration, events, exit_code in (
                    ('pass', contract(min_throughput_per_hour=72, max_job_p95_s=19, max_bottleneck_p95_s=2), successful_events(), 0),
                    ('fail', contract(), successful_events()[:-1], 1)):
                path = Path(directory) / (name + '.json')
                write_artifact(path, evaluate(configuration, events))
                completed = subprocess.run([sys.executable, '-m', 'amhs_simulator.validation_harness', str(path)],
                                           capture_output=True, text=True, check=False)
                self.assertEqual(completed.returncode, exit_code, completed.stderr)
            missing = subprocess.run([sys.executable, '-m', 'amhs_simulator.validation_harness', str(Path(directory) / 'missing')],
                                     capture_output=True, text=True, check=False)
            self.assertEqual(missing.returncode, 1)
            self.assertIn('Cannot replay artifact:', missing.stderr)

    def test_replay_ignores_cached_metrics_and_rejects_unknown_schema(self):
        result = evaluate(contract(), successful_events())
        changed = dict(result, metrics={'completion_rate': 0}, status='FAIL')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'changed.json'
            write_artifact(path, changed)
            self.assertEqual(replay(path), result)
            other = Path(directory) / 'other.json'
            write_artifact(other, dict(result, schema_version=99))
            with self.assertRaises(ValueError):
                replay(other)

    def test_contract_rejects_non_sequence_and_duplicate_monitor_names(self):
        for changes in ({'expected_job_ids': 'ab'}, {'safety_monitors': ('collision', 'collision')},
                        {'expected_job_ids': ('',)}, {'completion_target': True}):
            with self.assertRaises(ValueError):
                contract(**changes)


if __name__ == '__main__':
    unittest.main()
