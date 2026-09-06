"""Station state transitions supply timed harness evidence."""
from dataclasses import replace
import unittest
from amhs_simulator.station_cell import Handover
from amhs_simulator.validation_harness import Contract


def configuration(**changes):
    return replace(Contract('station-smoke', 'layout-v1', 'demand-v1', 'reference',
        7, 2, 0, 30, 40, ('a', 'b'), min_throughput_per_hour=240,
        max_job_p95_s=30, max_bottleneck_p95_s=10), **changes)


def finish_station(control, job, station, time):
    control.dock(job, station, stopped=True, time_s=time)
    control.transfer(job, confirmed=True, time_s=time+1)
    control.arm_clear(job, time_s=time+2)
    control.depart(job, time_s=time+3)


class StationEventTests(unittest.TestCase):
    def run_cell(self):
        control = Handover()
        control.request('a', 'burger_1', time_s=0)
        control.request('b', 'burger_2', time_s=0)
        control.dock('a', 'loading', stopped=True, time_s=1)
        for time in (2, 3):
            with self.assertRaises(ValueError):
                control.dock('b', 'loading', stopped=True, time_s=time)
        control.transfer('a', confirmed=True, time_s=4)
        control.arm_clear('a', time_s=5)
        control.depart('a', time_s=6)
        finish_station(control, 'b', 'loading', 7)
        finish_station(control, 'a', 'unloading', 11)
        finish_station(control, 'b', 'unloading', 15)
        control.close(time_s=40)
        return control

    def test_two_jobs_reconcile_independent_state_and_measured_waits(self):
        control = self.run_cell()
        result = control.evaluate(configuration())
        self.assertEqual(result['gates']['integrity']['status'], 'PASS')
        self.assertEqual(result['metrics']['completion_rate'], 1)
        self.assertEqual(result['metrics']['resources']['loading']['p95_s'], 5)
        self.assertEqual(result['simulator_snapshot'], result['final_snapshot'])
        self.assertEqual(result['gates']['safety']['status'], 'NOT_EVALUATED')
        self.assertEqual(result['status'], 'NOT_EVALUATED')
        self.assertIsInstance(control.events, tuple)
        self.assertEqual(control.events, self.run_cell().events)

    def test_acknowledgements_and_exclusivity(self):
        c = Handover()
        c.request('a', 'burger_1')
        for call in (lambda: c.dock('a', 'loading', stopped=1),
                     lambda: c.dock('a', 'unloading', stopped=True),
                     lambda: c.depart('a')):
            with self.assertRaises(ValueError): call()
        c.dock('a', 'loading', stopped=True)
        for call in (lambda: c.arm_clear('a'), lambda: c.transfer('a', confirmed=1),
                     lambda: c.depart('a')):
            with self.assertRaises(ValueError): call()
        c.transfer('a', confirmed=True)
        with self.assertRaises(ValueError): c.transfer('a', confirmed=True)
        c.arm_clear('a')
        c.depart('a')
        c.dock('a', 'unloading', stopped=True)
        c.transfer('a', confirmed=True)
        self.assertFalse(c.completed('a'))
        c.arm_clear('a')
        self.assertTrue(c.completed('a'))
        with self.assertRaises(ValueError): c.request('b', 'burger_1')
        with self.assertRaises(ValueError): c.arm_clear('a')
        c.depart('a')
        with self.assertRaises(ValueError): c.depart('a')
        c.request('b', 'burger_1')

    def test_time_identity_and_closed_run_validation(self):
        c = Handover()
        for job, device in (('', 'burger_1'), ('x', 'unknown')):
            with self.assertRaises(ValueError): c.request(job, device)
        c.request('a', 'burger_1', time_s=2)
        with self.assertRaises(ValueError): c.request('a', 'burger_2')
        for time in (True, -1, 1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                c.dock('a', 'loading', stopped=True, time_s=time)
        self.assertEqual(len(c.events), 1)
        c.close(time_s=40)
        with self.assertRaises(ValueError): c.close(time_s=40)
        with self.assertRaises(ValueError): c.request('b', 'burger_2', time_s=40)
        for changes in ({'fleet_size': 4}, {'safety_monitors': ('collision',)}):
            with self.assertRaises(ValueError): c.evaluate(configuration(**changes))

    def test_missing_clear_stays_unfinished_and_snapshot_is_detached(self):
        c = Handover()
        c.request('a', 'burger_1')
        finish_station(c, 'a', 'loading', 1)
        c.dock('a', 'unloading', stopped=True, time_s=5)
        c.transfer('a', confirmed=True, time_s=6)
        c.close(time_s=40)
        snapshot = c.snapshot()
        snapshot['jobs']['a']['state'] = 'completed'
        result = c.evaluate(configuration(expected_job_ids=('a',)))
        self.assertEqual(result['metrics']['unfinished'], 1)
        self.assertEqual(result['gates']['integrity']['status'], 'PASS')
        self.assertEqual(result['status'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
