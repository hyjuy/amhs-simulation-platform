"""Timed fixed-station handover model; acknowledgements come from its caller.

This domain model does not drive ROS/Gazebo motion or observe physical safety.
"""
import math
from .station_scene import add_cell
from .validation_harness import Event, evaluate


class Handover:
    """Keep loading/unloading exclusive until cargo and arm-clear acknowledgements."""

    def __init__(self, device_ids=('burger_1', 'burger_2')):
        device_ids = tuple(device_ids)
        if (not device_ids or any(not isinstance(d, str) or not d.strip() for d in device_ids)
                or len(set(device_ids)) != len(device_ids)):
            raise ValueError('device_ids must contain distinct nonempty identifiers')
        self.device_ids = device_ids
        self._jobs, self._active, self._owners, self._waiting = {}, {}, {}, {}
        self._events = []
        self._time = 0
        self._closed = False

    @property
    def events(self):
        return tuple(self._events)

    def _at(self, time_s):
        if self._closed:
            raise ValueError('run is closed')
        time_s = self._time if time_s is None else time_s
        if (isinstance(time_s, bool) or not isinstance(time_s, (int, float))
                or not math.isfinite(time_s) or time_s < self._time):
            raise ValueError('simulation time must be finite, nonnegative and nondecreasing')
        self._time = time_s

    def _emit(self, kind, job=None, resource=None):
        self._events.append(Event(str(len(self._events)+1), self._time, kind, job, resource))

    def _job(self, job_id):
        if job_id not in self._jobs:
            raise ValueError('unknown job')
        return self._jobs[job_id]

    def request(self, job_id, device_id, *, time_s=None):
        self._at(time_s)
        if not isinstance(job_id, str) or not job_id.strip() or job_id in self._jobs:
            raise ValueError('job identifier must be nonempty and unique')
        if device_id not in self.device_ids or device_id in self._active:
            raise ValueError('transport device is unknown or already has an active job')
        self._jobs[job_id] = dict(device=device_id, phase='to_loading', transferred=False,
                                 clear=False, requested_s=self._time, terminal_s=None)
        self._active[device_id] = job_id
        self._emit('requested', job_id)

    def dock(self, job_id, station, *, stopped, time_s=None):
        self._at(time_s)
        job = self._job(job_id)
        if station not in ('loading', 'unloading') or job['phase'] != 'to_' + station or stopped is not True:
            raise ValueError('docking requires a stopped device at its next station')
        key = (job_id, station)
        if key not in self._waiting:
            self._waiting[key] = self._time
            self._emit('wait_started', job_id, station)
        if station in self._owners:
            raise ValueError('station is occupied')
        self._emit('wait_ended', job_id, station)
        del self._waiting[key]
        self._owners[station] = job_id
        job.update(phase=station, transferred=False, clear=False)

    def transfer(self, job_id, *, confirmed, time_s=None):
        self._at(time_s)
        job = self._job(job_id)
        if job['phase'] not in ('loading', 'unloading') or job['transferred'] or confirmed is not True:
            raise ValueError('cargo transfer requires a new positive confirmation while docked')
        job['transferred'] = True

    def arm_clear(self, job_id, *, time_s=None):
        self._at(time_s)
        job = self._job(job_id)
        if job['phase'] not in ('loading', 'unloading') or not job['transferred'] or job['clear']:
            raise ValueError('arm clearance requires confirmed cargo transfer')
        job['clear'] = True
        if job['phase'] == 'unloading':
            job['terminal_s'] = self._time
            self._emit('completed', job_id)

    def depart(self, job_id, *, time_s=None):
        self._at(time_s)
        job = self._job(job_id)
        if job['phase'] not in ('loading', 'unloading') or not job['clear']:
            raise ValueError('departure requires confirmed cargo transfer and arm clearance')
        station = job['phase']
        del self._owners[station]
        job['phase'] = 'to_unloading' if station == 'loading' else 'done'
        if station == 'unloading':
            del self._active[job['device']]

    def completed(self, job_id):
        return self._job(job_id)['terminal_s'] is not None

    def close(self, *, time_s):
        self._at(time_s)
        self._emit('run_closed')
        self._closed = True

    def snapshot(self):
        """Copy domain state independently of the event ledger."""
        return {'time_s': self._time,
                'jobs': {key: {'requested_s': job['requested_s'],
                               'state': 'completed' if job['terminal_s'] is not None else 'unfinished',
                               'terminal_s': job['terminal_s']} for key, job in self._jobs.items()},
                'open_waits': [{'job_id': j, 'resource_id': r, 'started_s': t}
                               for (j, r), t in sorted(self._waiting.items())]}

    def evaluate(self, contract):
        """Score recorded handovers without claiming unimplemented safety observers."""
        if contract.fleet_size != len(self.device_ids):
            raise ValueError('contract fleet_size must match configured transport devices')
        if contract.safety_monitors:
            raise ValueError('station model has no physical safety observers')
        return evaluate(contract, self.events, simulator_snapshot=self.snapshot())
