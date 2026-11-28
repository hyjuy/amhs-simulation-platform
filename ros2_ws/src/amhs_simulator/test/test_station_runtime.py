import json
from pathlib import Path
import tempfile
import unittest

from amhs_simulator.station_runtime import StationRuntime
from amhs_simulator.validation_harness import Contract


def contract(**changes):
    values = dict(scenario_id='ros-test', layout_version='v1', demand_version='v1',
                  policy_version='v1', seed=1, fleet_size=2, measurement_start_s=0,
                  measurement_end_s=20, drain_end_s=30, expected_job_ids=['j1'])
    return Contract(**(values | changes))


class StationRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'run.json'
        self.runtime = StationRuntime(contract(), self.path)

    def send(self, action, time=1, **fields):
        return self.runtime.command(json.dumps(dict(action=action, **fields)), time)

    def test_reject_untrusted_schema_clock_and_confirmation(self):
        for payload, time in [('{}', 1), ('[]', 1), ('bad', 1),
                              ('{"action":"snapshot"}', 1),
                              ('{"action":"request","job_id":"j1","device_id":"burger_1"}', 0),
                              ('{"action":"request","job_id":"j1","device_id":"burger_1","time_s":1}', 1)]:
            self.assertFalse(self.runtime.command(payload, time)['accepted'])
        self.assertTrue(self.send('request', job_id='j1', device_id='burger_1')['accepted'])
        self.assertFalse(self.send('dock', job_id='j1', station='loading', stopped=1)['accepted'])
        self.assertFalse(self.send('dock', time=.5, job_id='j1', station='loading', stopped=True)['accepted'])
        self.assertEqual(self.runtime.control.snapshot()['jobs']['j1']['state'], 'unfinished')

    def test_busy_wait_event_survives_rejected_ack(self):
        self.send('request', job_id='j1', device_id='burger_1')
        self.send('request', job_id='j2', device_id='burger_2')
        self.send('dock', job_id='j1', station='loading', stopped=True)
        self.runtime.drain_events()
        response = self.send('dock', time=2, job_id='j2', station='loading', stopped=True)
        self.assertFalse(response['accepted'])
        self.assertEqual([e['kind'] for e in self.runtime.drain_events()], ['wait_started'])
        self.assertEqual(self.runtime.drain_events(), [])

    def test_real_ack_sequence_and_exact_deadline_artifact_once(self):
        self.send('request', job_id='j1', device_id='burger_1')
        for station, time in [('loading', 2), ('unloading', 6)]:
            self.assertTrue(self.send('dock', time=time, job_id='j1', station=station, stopped=True)['accepted'])
            self.assertFalse(self.send('depart', time=time, job_id='j1')['accepted'])
            self.assertTrue(self.send('transfer', time=time+1, job_id='j1', confirmed=True)['accepted'])
            self.assertTrue(self.send('arm_clear', time=time+2, job_id='j1')['accepted'])
            self.assertTrue(self.send('depart', time=time+3, job_id='j1')['accepted'])
        self.assertFalse(self.runtime.tick(29))
        self.assertTrue(self.runtime.tick(31))
        original = self.path.read_bytes()
        self.assertFalse(self.runtime.tick(32))
        self.assertEqual(self.path.read_bytes(), original)
        result = json.loads(original)
        self.assertEqual(result['events'][-1]['time_s'], 30)
        self.assertEqual(result['gates']['safety']['status'], 'NOT_EVALUATED')
        self.assertFalse(self.send('request', time=33, job_id='j2', device_id='burger_2')['accepted'])

    def test_command_after_deadline_closes_before_mutation(self):
        self.assertFalse(self.send('request', time=31, job_id='j1', device_id='burger_1')['accepted'])
        self.assertTrue(self.path.exists())
        self.assertEqual(self.runtime.control.snapshot()['jobs'], {})

    def test_contract_cannot_claim_physics_or_wrong_device_count(self):
        for source in [contract(safety_monitors=['collision']), contract(fleet_size=4)]:
            with self.assertRaises(ValueError):
                StationRuntime(source, self.path)


if __name__ == '__main__':
    unittest.main()
